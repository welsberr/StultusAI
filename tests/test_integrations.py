import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
SCRIPT=Path(__file__).resolve().parents[1]/'stultusai.py'
class Integration(unittest.TestCase):
    def test_forward_arguments_and_failure(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'r';subprocess.run([sys.executable,str(SCRIPT),'init',str(root)],check=True,capture_output=True)
            recorder=Path(d)/'tool'
            recorder.write_text('#!/usr/bin/env python3\nimport json,sys\nprint(json.dumps(sys.argv[1:]))\nsys.exit(7 if "fail" in sys.argv else 0)\n');recorder.chmod(0o755)
            checkout=Path(d)/'claimwright';(checkout/'tools/claimwright').mkdir(parents=True);(checkout/'tools/claimwright/Cargo.toml').write_text('')
            (root/'stultusai.local.json').write_text(json.dumps({'groundrecall_command':str(recorder),'groundrecall_workspace':'/workspace with spaces','claimwright_checkout':str(checkout),'cargo_command':str(recorder)}))
            r=subprocess.run([sys.executable,str(SCRIPT),'recall',str(root),'a; touch /tmp/not-a-command'],capture_output=True,text=True)
            self.assertEqual(r.returncode,0);self.assertEqual(json.loads(r.stdout)[2],'a; touch /tmp/not-a-command')
            r=subprocess.run([sys.executable,str(SCRIPT),'claimwright',str(root),'check'],capture_output=True,text=True)
            self.assertEqual(r.returncode,0);self.assertEqual(json.loads(r.stdout)[-2:],['check','.'])
            r=subprocess.run([sys.executable,str(SCRIPT),'claimwright',str(root),'publication','fail'],capture_output=True,text=True)
            self.assertEqual(r.returncode,7)
if __name__=='__main__':unittest.main()
