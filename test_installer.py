"""Run without Steam or copyrighted fixtures: python -B -m unittest -v."""
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import installer as di


class Transactions(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dest=Path(tmp.name)/'override'
        self.dest.mkdir()
        self.backup=Path(tmp.name)/'backup'
        self.original={n:b'original' for n in di.ORIGINALS}
        self.files={n:n.encode() for n in di.OUTPUTS}
        for n,b in self.original.items():
            (self.dest/n).write_bytes(b)
        for obj,data in [(di.ORIGINALS,self.original),(di.OUTPUTS,self.files)]:
            p=patch.dict(obj,{n:di.sha(b) for n,b in data.items()})
            p.start()
            self.addCleanup(p.stop)
        self.start=di.check_state(self.dest)

    def test_roundtrip(self):
        di.save_backup(self.backup,self.dest,self.original,{})
        di.transact(self.dest,self.start,self.files)
        states=di.check_state(self.dest)
        self.assertEqual(set(states.values()),{'installed'})
        data=di.load_backup(self.backup,self.dest)
        di.transact(self.dest,states,data,True)
        self.assertEqual(di.check_state(self.dest),self.start)

    def test_rollback_both_directions(self):
        for restoring in (False,True):
            if restoring:
                di.transact(self.dest,self.start,self.files)
            before=di.check_state(self.dest)
            real=di.write_one
            count=0
            def fail(*args):
                nonlocal count
                count+=1
                real(*args)
                if count==24:
                    raise OSError('simulated failure')
            with patch.object(di,'write_one',fail),self.assertRaises(OSError):
                di.transact(self.dest,before,self.original if restoring else self.files,restoring)
            self.assertEqual(di.check_state(self.dest),before)

    def test_unknown_change(self):
        n=di.SCRIPTS[3]
        (self.dest/n).write_bytes(b'unrelated')
        with self.assertRaises(ValueError):
            di.transact(self.dest,self.start,self.files)
        self.assertEqual((self.dest/n).read_bytes(),b'unrelated')
        self.assertFalse((self.dest/di.SCRIPTS[0]).exists())

    def test_bad_backup(self):
        di.save_backup(self.backup,self.dest,self.original,{})
        (self.backup/'kreia.dlg').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            di.load_backup(self.backup,self.dest)
        with self.assertRaises(ValueError):
            di.save_backup(self.backup,self.dest,self.original,{})

    def test_interrupted_install(self):
        n=di.SCRIPTS[0]
        (self.dest/n).write_bytes(self.files[n])
        di.transact(self.dest,di.check_state(self.dest),self.original,True)
        self.assertEqual(di.check_state(self.dest),self.start)
