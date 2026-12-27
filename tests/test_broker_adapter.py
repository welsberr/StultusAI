import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'stultusai.py'

class BrokerAdapter(unittest.TestCase):
    def test_info_discovery_verified_pull_and_no_promotion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/'research'
            subprocess.run([sys.executable,str(SCRIPT),'init',str(root)],check=True,capture_output=True)
            binary=Path(tmp)/'client'
            binary.write_text('#!/usr/bin/env python3\nimport json,sys\nprint(json.dumps(sys.argv[1:]))\nsys.exit(7 if "fail" in sys.argv else 0)\n')
            binary.chmod(0o755)
            config={'broker_command':str(binary),'broker_url':'https://broker.example.invalid','broker_token_file':str(Path(tmp)/'token')}
            (root/'stultusai.local.json').write_text(json.dumps(config))
            def call(*args):
                return subprocess.run([sys.executable,str(SCRIPT),'broker',str(root),*args],capture_output=True,text=True)
            info=call('info')
            self.assertEqual(info.returncode,0)
            self.assertNotIn('--token-file',json.loads(info.stdout))
            d=call('catalog-discover','--realm','realm','--scope','scope','--query','research')
            self.assertEqual(d.returncode,0)
            self.assertIn('--token-file',json.loads(d.stdout))
            p=call('bundle-pull','--subscription','sub','--local-subscription',tmp+'/sub.json','--verification-key-file',tmp+'/public.pem','--key-id','key')
            self.assertEqual(p.returncode,0)
            argv=json.loads(p.stdout)
            self.assertIn('--local-subscription',argv)
            self.assertIn('--verification-key-file',argv)
            self.assertIn(str(root/'private/federation/incoming'),argv)
            self.assertEqual((root/'private/federation/incoming').stat().st_mode & 0o777,0o700)
            self.assertNotIn('--verified-locally',argv)
            self.assertNotEqual(call('bundle-submit').returncode,0)
            self.assertNotEqual(call('bundle-pull','--subscription','sub').returncode,0)
            self.assertEqual(call('catalog-discover','--realm','fail','--scope','scope').returncode,7)
            # A substituted quarantine path must not redirect outside the workspace.
            incoming=root/'private/federation/incoming'
            incoming.rmdir()
            incoming.symlink_to(Path(tmp),target_is_directory=True)
            self.assertNotEqual(call('bundle-pull','--subscription','sub','--local-subscription',tmp+'/sub.json','--verification-key-file',tmp+'/public.pem','--key-id','key').returncode,0)

if __name__ == '__main__': unittest.main()
