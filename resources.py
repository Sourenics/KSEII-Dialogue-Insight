"""Read the subset of Odyssey resources used by the local English pilot."""
import hashlib
import struct
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def u(data, offset):
    return struct.unpack_from('<I', data, offset)[0]


def pack(value):
    return struct.pack('<I', value)


def name(raw):
    return raw.rstrip(b'\0').decode('ascii').lower()


class Dlg:
    def __init__(self, data):
        if data[:8] != b'DLG V3.2':
            raise ValueError('Expected DLG V3.2')
        self.data = data
        (self.st, self.ns, self.ft, self.nf, self.lt, self.nl,
         self.fd, self.size, self.fi, self.fs, self.li, self.ls) = struct.unpack_from('<12I', data, 8)
        if not (56 == self.st and self.st+12*self.ns == self.ft
                and self.ft+12*self.nf == self.lt and self.lt+16*self.nl == self.fd
                and self.fd+self.size == self.fi and self.fi+self.fs == self.li
                and self.li+self.ls == len(data)):
            raise ValueError('Unsupported layout')
        self.nodes = []
        self.texts = {}
        for i in range(self.ns):
            _, start, count = struct.unpack_from('<3I', data, self.st+12*i)
            fields = [start] if count == 1 else struct.unpack_from('<%dI' % count, data, self.fi+start) if count else []
            node = {}
            for field in fields:
                p = self.ft+12*field
                t, label, v = struct.unpack_from('<3I', data, p)
                key = data[self.lt+16*label:self.lt+16*label+16].rstrip(b'\0').decode('ascii')
                o = self.fd+v
                if t == 15:
                    v = struct.unpack_from('<%dI' % u(data, self.li+v), data, self.li+v+4)
                elif t == 11:
                    v = name(data[o+1:o+1+data[o]])
                elif t == 10:
                    v = data[o+4:o+4+u(data, o)]
                elif t == 12 and key == 'Text':
                    v = data[o:o+4+u(data, o)]
                    self.texts[i] = p+8
                elif t == 5:
                    v = struct.unpack_from('<i', data, p+8)[0]
                node[key] = v
            self.nodes.append(node)
        self.root = self.nodes[0]


class Key:
    def __init__(self, game):
        self.game = game
        self.k = k = (game/'chitin.key').read_bytes()
        self.ids = {}
        for i in range(u(k, 12)):
            n, t, r = struct.unpack_from('<16sHI', k, u(k, 20)+22*i)
            self.ids[name(n), t] = r

    def read(self, script, t=2010):
        k = self.k
        r = self.ids[script, t]
        j = u(k, 16)+12*(r >> 20)
        o = u(k, j+4)
        path = self.game/name(k[o:o+struct.unpack_from('<H', k, j+8)[0]])
        with path.open('rb') as f:
            f.seek(u(f.read(20), 16)+16*(r & 1048575))
            _, offset, size, kind = struct.unpack('<4I', f.read(16))
            if kind != t:
                raise ValueError(script)
            f.seek(offset)
            return f.read(size)
