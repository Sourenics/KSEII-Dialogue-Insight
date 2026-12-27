from resources import Dlg, sha, pack, u, struct

def patch(data,lines,hooks):
    d = Dlg(data)
    head = bytearray(data[:d.fi])
    changes = {}

    def update(section, index, key, payload, expected):
        node = d.root[section][index]
        _, start, count = struct.unpack_from('<3I', data, d.st+12*node)
        fields = struct.unpack_from('<%dI' % count, data, d.fi+start)
        offsets = [d.ft+12*f for f in fields]
        def field_name(p):
            x = d.lt+16*u(data, p+4)
            return data[x:x+16].rstrip(b'\0').decode('ascii')
        p, = [p for p in offsets if field_name(p) == key]
        if u(data, p) != (11 if key == 'Script2' else 12):
            raise ValueError(key)
        head[p+8:p+12] = pack(len(head)-d.fd)
        head.extend(payload)
        changes[p+8] = data[p+8:p+12]
        d.nodes[node][key] = expected



    for idx,line in lines.items():
        raw = pack(16+len(line))+pack(0xffffffff)+pack(1)+pack(0)+pack(len(line))+line
        update('ReplyList',idx,'Text',raw,raw)
    for idx,script in hooks.items():
        if d.nodes[d.root['EntryList'][idx]]['Script2'] or len(script)>16:
            raise ValueError('Unsafe hook')
        update('EntryList',idx,'Script2',bytes([len(script)])+script.encode(),script)
    for p in (36,40,48):
        head[p:p+4] = pack(u(data,p)+len(head)-d.fi)
        changes[p] = data[p:p+4]
    out = bytes(head)+data[d.fi:]
    restored = bytearray(out[:d.fi]+out[len(head):])
    for p,original in changes.items():
        restored[p:p+4] = original
    if restored != data or len(changes)!=3+len(hooks)+len(lines) or Dlg(out).nodes != d.nodes:
        raise ValueError('Unexpected DLG changes')
    return out
