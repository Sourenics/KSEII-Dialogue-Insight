"""English TSLRCM pilot. No installation or game writes."""
import json
from pathlib import Path
from resources import Dlg, Key, sha, pack, u

HERE = Path(__file__).resolve().parent
PROFILE = json.loads((HERE/'profile.json').read_text())
GAME = 'Knights of the Old Republic II'
ITEM = '485537937'
NPC = {0: 'Atton', 4: 'Handmaiden', 6: 'Kreia', 9: 'Visas', 11: 'Disciple'}
DIALOGS = ('kreia', 'atton', 'visasmarr')
NONE = 0xffffffff
def line(tlk, ref):
    if tlk[:8] != b'TLK V3.0' or u(tlk, 8) or ref >= u(tlk, 12):
        raise ValueError('Invalid English TLK or reference')
    p = 20+40*ref
    start, length = u(tlk, 16)+u(tlk, p+28), u(tlk, p+32)
    if start+length > len(tlk):
        raise ValueError('Invalid TLK offset')
    return tlk[start:start+length]


def effect(script, param):
    if script == 'a_visas_teach' and param in (270, 182, 6, 14, 261, 262, 263, 264, 266, 267, 268):
        return 'Teach: Visas'
    if script not in PROFILE['scripts']:
        return None
    if script in ('a_influence_inc', 'a_influence_dec'):
        if param in NPC:
            sign = '+' if script.endswith('_inc') else '-'
            return f'{sign} Influence: {NPC[param]}'
    elif script == 'a_giveforcesight':
        return 'Learn: Force Sight'
    elif script in ('a_givelight', 'a_givedark') and param <= 0:
        return None
    elif script in ('a_givelight', 'a_lightsml', 'a_lightmed'):
        return '+ Light'
    elif script in ('a_givedark', 'a_darksml', 'a_darkmed', 'a_darkhigh'):
        return '+ Dark'
    return None


def gate(link):
    keys = ['Active', 'Active2', 'Not', 'Not2', 'Logic']
    keys += [f'Param{x}{b}' for b in ('', 'b') for x in range(1, 6)]
    keys += ['ParamStrA', 'ParamStrB']
    return {k: v.hex() if isinstance(v, bytes) else v for k in keys if (v := link.get(k))}


def explicit_outcome(d, link, tlk):
    raw = d.nodes[d.root['EntryList'][link['Index']]]['Text']
    ref = u(raw, 4)
    if ref == NONE:
        text = raw[20:] if len(raw) >= 20 and u(raw, 8) == 1 and u(raw, 12) == 0 else b''
    else:
        text = line(tlk, ref) if tlk is not None else b''
    return any(marker in text.lower() for marker in (b'[influence: success]', b'[influence: failure]'))


def analyze(d, index, tlk=None):
    """Stop before another visible choice. Keep branch evidence without guessing predicates."""
    events, unknown, branches = [], [], []
    def visit(kind, idx, conditional, seen):
        key = (kind, idx)
        if key in seen or len(seen) >= 24:
            unknown.append('cycle or depth limit')
            return
        node = d.nodes[d.root[kind+'List'][idx]]
        where = f'{kind}[{idx}]'
        for slot, suffix in [('Script', ''), ('Script2', 'b')]:
            script = node[slot]
            if not script:
                continue
            params = [node['ActionParam'+str(i)+suffix] for i in range(1, 6)]
            label = effect(script, params[0])
            if label:
                events.append(dict(node=where, slot=slot, script=script, params=params,
                                   label=label, status='conditional' if conditional else 'confirmed'))
            else:
                unknown.append(f'{where}.{slot} {script}')
        if kind == 'Entry':
            links = node['RepliesList']
            # Traverse only if every alternative is an empty continuation.
            alternatives = [d.nodes[j] for j in links]
            for link in alternatives:
                raw = d.nodes[d.root['ReplyList'][link['Index']]]['Text']
                if u(raw, 4) != NONE or len(raw) != 20 or u(raw, 16):
                    return
            for link in alternatives:
                branches.append([where, link['Index'], gate(link)])
                visit('Reply', link['Index'], True, seen | {key})
            return
        fallback = False
        links = node['EntriesList']
        for pos, j in enumerate(links):
            link = d.nodes[j]
            pred = gate(link)
            guarded = bool(link['Active'] or link['Active2'] or link['Not'] or link['Not2'])
            for slot, suffix in [('Active', ''), ('Active2', 'b')]:
                if link[slot] in ('c_influence_bet', 'c_influence_gt'):
                    npc = NPC.get(link['Param1'+suffix])
                    alternative = d.nodes[links[pos+1]] if pos+1 < len(links) else None
                    fallback_message = (alternative and not alternative['Active'] and not alternative['Active2']
                                        and explicit_outcome(d, alternative, tlk))
                    if npc and (explicit_outcome(d, link, tlk) or fallback_message):
                        events.append(dict(node=where, slot=slot, script=link[slot], gate=pred,
                                           label='Influence Check', npc=npc,
                                           status='conditional' if conditional or fallback or link['Active2'] else 'confirmed'))
            if guarded or fallback:
                branches.append([where, link['Index'], pred])
            visit('Entry', link['Index'], conditional or guarded or fallback, seen | {key})
            if not guarded:
                break
            fallback = True
    visit('Reply', index, False, set())
    labels = {}
    for e in events:
        label = e['label']
        labels[label] = labels.get(label, True) and e['status'] == 'conditional'
    prefix = ''.join('['+key+('?' if maybe and key != 'Influence Check' else '')+'] ' for key, maybe in labels.items())
    return dict(index=index, prefix=prefix, evidence=events, branches=branches, unknown=unknown)


def localized(text):
    return pack(16+len(text))+pack(NONE)+pack(1)+pack(0)+pack(len(text))+text


def patch(d, replacements):
    head = bytearray(d.data[:d.fi])
    for idx, raw in replacements.items():
        p = d.texts[d.root['ReplyList'][idx]]
        head[p:p+4] = pack(len(head)-d.fd)
        head.extend(localized(raw))
    extra = len(head)-d.fi
    for p in (36, 40, 48):
        head[p:p+4] = pack(u(d.data, p)+extra)
    return bytes(head)+d.data[d.fi:]


def verify(original, result, replacements):
    """Check all bytes, including unparsed data, plus every edited GFF field."""
    a, b = Dlg(original), Dlg(result)
    if a.root != b.root or a.ns != b.ns or a.texts != b.texts:
        raise ValueError('Structure changed')
    restored = bytearray(result[:a.fi]+result[b.fi:])
    for p in (36, 40, 48):
        restored[p:p+4] = original[p:p+4]
    end = a.fi
    for idx, text in replacements.items():
        i = a.root['ReplyList'][idx]
        p = a.texts[i]
        raw = b.nodes[i]['Text']
        if (b.fd+u(result, p) != end or raw[20:] != text or u(raw, 4) != NONE
                or u(raw, 8) != 1 or u(raw, 12) != 0 or u(raw, 16) != len(text)):
            raise ValueError('Wrong replacement')
        restored[p:p+4] = original[p:p+4]
        end += len(raw)
    if end != b.fi or bytes(restored) != original or len(set(a.texts.values())) != len(a.texts):
        raise ValueError('Unapproved binary change')


def build(data, base, mod):
    d = Dlg(data)
    incoming = {}
    for idx, i in enumerate(d.root['EntryList']):
        for j in d.nodes[i]['RepliesList']:
            link = d.nodes[j]
            incoming.setdefault(link['Index'], []).append([idx, gate(link)])
    edits, rows = {}, []
    for idx, i in enumerate(d.root['ReplyList']):
        raw = d.nodes[i]['Text']
        ref = u(raw, 4)
        if ref == NONE:
            if len(raw) != 20 or u(raw, 16):
                raise ValueError('Unexpected inline text')
            continue
        row = analyze(d, idx, mod)
        row.update(strref=ref, field_offset=d.texts[i], incoming=incoming.get(idx, []))
        rows.append(row)
        if not row['prefix']:
            row['skip'] = 'unknown'
            continue
        text = line(mod, ref)
        if not text.strip() or text != line(base, ref) or u(raw, 8) or not row['incoming']:
            row['skip'] = 'ambiguous text or unlinked'
            continue
        edits[idx] = row['prefix'].encode('ascii')+text
        row['original_text_sha256'] = sha(text)
    result = patch(d, edits)
    verify(data, result, edits)
    return result, dict(source_sha256=sha(data), test_sha256=sha(result),
                        replies=len(d.root['ReplyList']), referenced=len(rows),
                        tagged=len(edits), records=rows)


