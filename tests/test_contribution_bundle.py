import importlib.util,json,os,sys,tempfile,unittest
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
HAVE=importlib.util.find_spec('groundrecall') is not None
@unittest.skipUnless(HAVE,'GroundRecall optional dependency unavailable')
class Bundle(unittest.TestCase):
 def test_real_groundrecall_round_trip_and_boundaries(self):
  from contribution_bundle import prepare
  from groundrecall.change_feed import FederationSubscription, import_incremental_change_bundle_to_quarantine
  from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
  from cryptography.hazmat.primitives import serialization
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)
   sample=json.loads((root/'examples/synthetic-contribution.json').read_text())
   (p/'manifest.json').write_text(json.dumps(sample))
   sub=FederationSubscription(subscription_id='synthetic-sub',producer_instance_id='synthetic-producer',scope_ids=['synthetic:scope'],record_kinds=['contribution'],change_kinds=['upsert'],maximum_release_level='internal',realm_id='synthetic:realm',audience='team',trusted_instance_ids=['synthetic-producer'],auto_accept=False)
   (p/'subscription.json').write_text(sub.model_dump_json())
   private=Ed25519PrivateKey.generate()
   pem=private.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())
   public=private.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
   (p/'key.pem').write_bytes(pem);(p/'key.pem').chmod(0o600)
   bundle=p/'bundle.json'
   prepare(p/'manifest.json',p/'subscription.json',p/'key.pem','synthetic-key',bundle)
   data=json.loads(bundle.read_text())
   self.assertEqual(data['events'][0]['payload']['metadata']['stultusai_manifest'],sample)
   self.assertEqual(data['events'][0]['scope_id'],'synthetic:scope')
   result=import_incremental_change_bundle_to_quarantine(bundle,p/'quarantine',verification_key=public,subscription=sub,key_id='synthetic-key')
   self.assertEqual(result.decision,'quarantined')
   with self.assertRaises(FileExistsError):prepare(p/'manifest.json',p/'subscription.json',p/'key.pem','synthetic-key',bundle)
   bad=sub.model_copy(update={'scope_ids':['private:scope','other:scope']})
   (p/'bad.json').write_text(bad.model_dump_json())
   with self.assertRaises(ValueError):prepare(p/'manifest.json',p/'bad.json',p/'key.pem','synthetic-key',p/'badbundle.json')
   open_sub=sub.model_copy(update={'scope_ids':[],'realm_id':'','audience':'','record_kinds':[],'change_kinds':[]})
   (p/'open.json').write_text(open_sub.model_dump_json())
   prepare(p/'manifest.json',p/'open.json',p/'key.pem','synthetic-key',p/'open-bundle.json',scope_id='team:scope')
   self.assertEqual(json.loads((p/'open-bundle.json').read_text())['events'][0]['scope_id'],'team:scope')
   sensitive=dict(sample,release='private');(p/'private.json').write_text(json.dumps(sensitive))
   with self.assertRaises(ValueError):prepare(p/'private.json',p/'subscription.json',p/'key.pem','synthetic-key',p/'private-bundle.json')
   real=dict(sample,id='proposal-1',human='researcher-a',assistant='assistant-a',release='confidential',
             source_refs=[{'reference':'doi:10.example/source','access':'abstract','locator':'abstract'}])
   (p/'real.json').write_text(json.dumps(real))
   generic=sub.model_copy(update={'subscription_id':'team-sub','producer_instance_id':'host-a','scope_ids':['team:project'],'realm_id':'team:realm','trusted_instance_ids':['host-a'],'maximum_release_level':'confidential'})
   (p/'generic.json').write_text(generic.model_dump_json())
   prepare(p/'real.json',p/'generic.json',p/'key.pem','real-key',p/'generic-bundle.json')
   exported=json.loads((p/'generic-bundle.json').read_text())['events'][0]
   self.assertEqual(exported['scope_id'],'team:project')
   self.assertEqual(exported['release_level'],'confidential')
   self.assertEqual(exported['payload']['contributor_id'],'researcher-a')
   (p/'key.pem').chmod(0o644)
   with self.assertRaises(ValueError):prepare(p/'manifest.json',p/'subscription.json',p/'key.pem','synthetic-key',p/'badkey.json')
if __name__=='__main__':unittest.main()
