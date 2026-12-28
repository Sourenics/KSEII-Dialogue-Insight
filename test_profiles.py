import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import installer as di


class Profiles(unittest.TestCase):
    def test_base_restore_after_workshop_download(self):
        for variant in ('loose','packed'):
            with self.subTest(variant=variant), TemporaryDirectory() as tmp:
                root=Path(tmp).resolve()
                game,mod=di.locations(root/'steamapps')
                dest=game/'override'
                dest.mkdir(parents=True)
                name='handmaiden.dlg'
                before={name:b'original'} if variant=='loose' else {}
                if before:
                    (dest/name).write_bytes(before[name])
                files={name:b'changed','di08_0000000000.ncs':b'token'}
                profile=dict(loose={},packed={},override_hash=di.sha(b'original'))
                profile[variant]={n:di.sha(b) for n,b in files.items()}
                profile['packed' if variant=='loose' else 'loose']={n:di.sha(b+b'x') for n,b in files.items()}
                with (patch.object(di,'BASE',profile), patch.object(di,'closed'),
                      patch.object(di,'backup_path',return_value=root/'backup'),
                      patch.object(di.vanilla,'build',return_value=(files,{})),
                      patch('builtins.input',side_effect=['INSTALL','RESTORE']),redirect_stdout(io.StringIO())):
                    di.base_mode(game,mod,'install')
                    self.assertTrue(di.base_present(dest))
                    mod.mkdir(parents=True)
                    with self.assertRaisesRegex(ValueError,'clean base'):
                        di.base_mode(game,mod,'install')
                    di.base_mode(game,mod,'restore')
                    self.assertFalse(di.base_present(dest))
                    self.assertEqual({p.name:p.read_bytes() for p in dest.iterdir()},before)

    def test_migration_notice(self):
        for word in ('TSLRCM authors','Dialogue Insight alone','RESTORE','INSTALL','deadlystream.com'):
            self.assertIn(word,di.SWITCH)
