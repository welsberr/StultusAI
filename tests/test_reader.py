import json, subprocess, sys, tempfile, time, unittest, urllib.error, urllib.request
from pathlib import Path
SCRIPT = Path(__file__).resolve().parents[1] / "stultusai.py"
class Reader(unittest.TestCase):
    def test_reader_and_origin(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)/"project"
            subprocess.run([sys.executable,str(SCRIPT),"init",str(root)],check=True,capture_output=True)
            (root/"editions"/"chapter.md").write_text("A family survives.\n")
            proc = subprocess.Popen([sys.executable,str(SCRIPT),"serve",str(root),"--no-browser"],stdout=subprocess.PIPE,text=True)
            try:
                line=proc.stdout.readline().strip()
                base=line.split(" at ")[1].split("  ")[0]
                def get(path):
                    return json.load(urllib.request.urlopen(base+path))
                self.assertEqual(get('/api/files'),['editions/chapter.md'])
                doc=get('/api/document?name=editions%2Fchapter.md')
                self.assertIn('family',doc['pages'][0])
                payload=json.dumps({'action':'create','text':'Check this','source':doc['name'],'page':1,'quote':'family','sha256':doc['sha256']}).encode()
                req=urllib.request.Request(base+'/api/notes',payload,{'Content-Type':'application/json','Origin':base})
                n=json.load(urllib.request.urlopen(req))
                self.assertEqual(n['quote'],'family')
                bad=urllib.request.Request(base+'/api/notes',payload,{'Content-Type':'application/json','Origin':'http://evil.invalid'})
                with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(bad)
                self.assertEqual(e.exception.code,403)
                (root/'editions'/'chapter.md').write_text('Changed')
                with self.assertRaises(urllib.error.HTTPError): urllib.request.urlopen(req)
                self.assertEqual(len(get('/api/notes')),1)
                action={'kind':'decision','title':'Which test?','why':'Decide next work','options':[{'name':'A','consequence':'fast','script':'echo A'},{'name':'B','consequence':'thorough'}]}
                body=json.dumps({'action':'create','item':action}).encode()
                bad=urllib.request.Request(base+'/api/actions',body,{'Content-Type':'application/json','Origin':'http://evil.invalid'})
                with self.assertRaises(urllib.error.HTTPError) as error: urllib.request.urlopen(bad)
                self.assertEqual(error.exception.code,403)
                request=urllib.request.Request(base+'/api/actions',body,{'Content-Type':'application/json','Origin':base})
                item=json.load(urllib.request.urlopen(request))
                self.assertEqual(get('/api/actions')[0]['id'],item['id'])
                body=json.dumps({'action':'status','id':item['id'],'status':'done','note':'Verified','choice':'A'}).encode()
                request=urllib.request.Request(base+'/api/actions',body,{'Content-Type':'application/json','Origin':base})
                item=json.load(urllib.request.urlopen(request))
                self.assertEqual((item['status'],item['events'][0]['choice']),('done','A'))
            finally:
                proc.terminate();proc.wait(timeout=5);proc.stdout.close()
if __name__ == '__main__': unittest.main()
