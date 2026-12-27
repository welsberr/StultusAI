import importlib.util,json,os,sqlite3,tempfile,unittest
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'ops/broker_backup.py'
spec=importlib.util.spec_from_file_location('broker_backup',source)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class BrokerBackupTest(unittest.TestCase):
 def test_snapshot_restore_and_tampering(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)/'pilot';root.mkdir(mode=0o700)
   c=sqlite3.connect(root/'broker.sqlite3');c.execute('create table example(value text)');c.execute("insert into example values('synthetic')");c.commit()
   (root/'auth.json').write_text('{}');(root/'alice.token').write_text('synthetic')
   snap=Path(tmp)/'snapshot';module.backup(root,snap)
   c.execute("insert into example values('after snapshot')");c.commit();c.close()
   target=Path(tmp)/'restored';module.restore(snap,target)
   c=sqlite3.connect(target/'broker.sqlite3');self.assertEqual(c.execute('select count(*) from example').fetchone()[0],1);c.close()
   self.assertEqual((target/'alice.token').read_text(),'synthetic')
   self.assertEqual((target.stat().st_mode & 0o777),0o700)
   with self.assertRaises(FileExistsError):module.restore(snap,target)
   (snap/'alice.token').write_text('changed')
   with self.assertRaises(ValueError):module.restore(snap,Path(tmp)/'bad')
   self.assertFalse((Path(tmp)/'bad').exists())
if __name__=='__main__':unittest.main()
