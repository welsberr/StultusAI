import json, subprocess, sys, tempfile, unittest
from pathlib import Path
CLI=Path(__file__).resolve().parents[1]/'federation_records.py'
def record():
    return {'schema_version':'stultusai.contribution.v1','id':'synthetic-1','project':'sample',
      'human':'participant-a','assistant':'assistant-a','claim':'A test claim','state':'exploratory',
      'release':'internal','source_refs':[{'reference':'doi:10.example/test','access':'metadata','locator':'abstract'}],
      'revision':'git:example','limitations':'Synthetic only'}
class Records(unittest.TestCase):
    def test_preview_and_immutable_prepare(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'input.json').write_text(json.dumps(record()))
            command=[sys.executable,str(CLI)]
            self.assertEqual(subprocess.run(command+['prepare',str(p/'input.json'),str(p/'out.json')],capture_output=True).returncode,0)
            self.assertEqual(json.loads((p/'out.json').read_text())['human'],'participant-a')
            self.assertNotEqual(subprocess.run(command+['prepare',str(p/'input.json'),str(p/'out.json')],capture_output=True).returncode,0)
            result=subprocess.run(command+['preview',str(p/'out.json')],capture_output=True,text=True)
            self.assertIn('No content sent',result.stdout)
            bad=record();bad['source_refs'][0]['access']='confirmed';(p/'bad.json').write_text(json.dumps(bad))
            self.assertNotEqual(subprocess.run(command+['preview',str(p/'bad.json')],capture_output=True).returncode,0)
if __name__=='__main__':unittest.main()
