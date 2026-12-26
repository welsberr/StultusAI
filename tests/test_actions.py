import importlib.util, json, subprocess, sys, tempfile, unittest
from pathlib import Path
repo=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(repo))
import action_items

class Actions(unittest.TestCase):
    def test_decision_and_history(self):
        with tempfile.TemporaryDirectory() as d:
            x={'kind':'decision','title':'Select a test','why':'The choice changes the evidence',
               'options':[{'name':'A','consequence':'Fast','script':'echo safe'}, {'name':'B','consequence':'Slow'}],
               'recommendation':'A','source':'draft.pdf','locator':'p. 2'}
            a=action_items.create(d,x)
            self.assertEqual(a['priority'],'high')
            self.assertEqual(a['options'][0]['script'],'echo safe')
            action_items.disposition(d,a['id'],'deferred','Need time','A')
            b=action_items.disposition(d,a['id'],'done','Finished','B')
            self.assertEqual(b['status'],'done')
            self.assertEqual([e['choice'] for e in b['events']],['A','B'])
            with self.assertRaises(ValueError):action_items.disposition(d,a['id'],'done','', 'A')
            with self.assertRaises(ValueError):action_items.disposition(d,'../bad','done','x')
            with self.assertRaises(ValueError):action_items.disposition(d,a['id'],'done','x','C')
            with self.assertRaises(ValueError):action_items.create(d,dict(x,options=x['options'][:1]))
            with self.assertRaises(ValueError):action_items.create(d,dict(x,recommendation='C'))
            self.assertEqual(len(action_items.read_all(d)),1)
    def test_feedback_without_options(self):
        with tempfile.TemporaryDirectory() as d:
            a=action_items.create(d,{'kind':'feedback','title':'Read passage','why':'Potential connection','quote':'Example'})
            self.assertEqual(a['options'],[])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'research'; exe=repo/'stultusai.py'
            subprocess.run([sys.executable,str(exe),'init',str(root)],check=True,capture_output=True)
            result=subprocess.run([sys.executable,str(exe),'action-add',str(root),str(repo/'examples/human-action.json')],check=True,capture_output=True,text=True)
            item=json.loads(result.stdout)
            inbox=subprocess.check_output([sys.executable,str(exe),'action-inbox',str(root)],text=True)
            self.assertIn(item['id'],inbox)
            subprocess.run([sys.executable,str(exe),'action-status',str(root),item['id'],'done','Reviewed','--choice','Recalculate'],check=True,capture_output=True)
            self.assertEqual(json.loads(subprocess.check_output([sys.executable,str(exe),'action-inbox',str(root)],text=True)),[])
            self.assertEqual(len(json.loads(subprocess.check_output([sys.executable,str(exe),'action-inbox',str(root),'--all'],text=True))),1)
            self.assertIn('action-items/',(root/'.gitignore').read_text())
if __name__=='__main__': unittest.main()
