import copy, importlib.util, json, sys, tempfile, unittest
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
HAVE=importlib.util.find_spec('groundrecall') is not None
@unittest.skipUnless(HAVE,'GroundRecall optional dependency unavailable')
class RoundTrip(unittest.TestCase):
 def test_native_receipts_conflict_and_binding(self):
  import review_receipts as r
  from review_receipt_bundle import prepare, receive
  from groundrecall.change_feed import FederationSubscription
  from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
  from cryptography.hazmat.primitives import serialization
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); source=p/'source';source.mkdir(mode=0o700);ledger=p/'ledger';ledger.mkdir(mode=0o700);q=p/'quarantine';q.mkdir(mode=0o700)
   contribution=json.loads((root/'examples/synthetic-contribution.json').read_text())
   c=p/'contribution.json';c.write_text(json.dumps(contribution))
   alice=r.record(source,contribution,'alice','assistant-a','accept','Looks sound')
   bob=r.record(source,contribution,'bob','assistant-b','reject','Missing check')
   sub=FederationSubscription(subscription_id='test-sub',producer_instance_id='producer',scope_ids=['team:scope'],
      record_kinds=['contribution_review_receipt'],change_kinds=['upsert'],maximum_release_level='internal',
      realm_id='team:realm',audience='team',trusted_instance_ids=['producer'],auto_accept=False)
   sp=p/'subscription.json';sp.write_text(sub.model_dump_json())
   private=Ed25519PrivateKey.generate()
   key=p/'key.pem';key.write_bytes(private.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()));key.chmod(0o600)
   pub=p/'public.pem';pub.write_bytes(private.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
   for rec in (alice,bob):
    bundle=p/(rec['reviewer_id']+'.json')
    prepare(source/(rec['receipt_id']+'.json'),c,sp,key,'key-1',bundle,release='internal')
    first=receive(bundle,c,sp,pub,'key-1',q,ledger)
    self.assertFalse(first['duplicate'])
    again=receive(bundle,c,sp,pub,'key-1',q,ledger)
    self.assertTrue(again['duplicate'])
   state=r.summarize(ledger,contribution)
   self.assertTrue(state['conflict']);self.assertEqual(len(state['active_receipts']),2)
   self.assertTrue(list(q.rglob('*.json')))
   self.assertIn('No broker acknowledgement',again['statement'])
   changed=copy.deepcopy(contribution);changed['claim']='Different revision';changedfile=p/'changed.json';changedfile.write_text(json.dumps(changed))
   with self.assertRaises(ValueError):receive(p/'alice.json',changedfile,sp,pub,'key-1',q,ledger)
   bad=sub.model_copy(update={'producer_instance_id':'someone-else','trusted_instance_ids':['someone-else']});(p/'wrong.json').write_text(bad.model_dump_json())
   with self.assertRaises(ValueError):receive(p/'alice.json',c,p/'wrong.json',pub,'key-1',q,ledger)
   with self.assertRaises(ValueError):prepare(source/(alice['receipt_id']+'.json'),c,sp,key,'key-1',p/'private.json',release='private')
   self.assertEqual(len(list(ledger.glob('*.json'))),2)
   # A colliding receipt ID with different signed content must never overwrite.
   changed_receipt=dict(alice,rationale='Changed rationale')
   altered=p/'altered.json';altered.write_text(json.dumps(changed_receipt))
   changed_bundle=p/'altered-bundle.json';prepare(altered,c,sp,key,'key-1',changed_bundle,release='internal')
   with self.assertRaises(ValueError):receive(changed_bundle,c,sp,pub,'key-1',q,ledger)
   auto=sub.model_copy(update={'auto_accept':True});(p/'auto.json').write_text(auto.model_dump_json())
   with self.assertRaises(ValueError):receive(p/'alice.json',c,p/'auto.json',pub,'key-1',q,ledger)

 def test_two_synthetic_collaborators_exchange_review(self):
  import review_receipts as r
  from review_receipt_bundle import prepare,receive
  from groundrecall.change_feed import FederationSubscription,FederationChangeBundle
  from groundrecall.federation_broker_server import provision_token
  from groundrecall.federation_broker_pilot import _http_server,_stop_server,_client,_key_pair,_enroll,_submit_bundle
  from groundrecall.federation_broker_contract import SubscriptionCreateRequest,SubscriptionReceipt,ChangeBundlePullRequest,ChangeBundlePage
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); auth=p/'auth.json';db=p/'broker.sqlite3'
   operator=provision_token(auth,'operator',administrator=True);at=provision_token(auth,'alice');bt=provision_token(auth,'bob')
   server,thread,url=_http_server(db,auth)
   try:
    admin,alice,bob=(_client(url,t) for t in (operator,at,bt))
    _,alice_key,alice_public=_key_pair();_,_,bob_public=_key_pair()
    _enroll(alice,admin,producer_id='reviewer-a',key_id='key-a',public_pem=alice_public)
    _enroll(bob,admin,producer_id='receiver-b',key_id='key-b',public_pem=bob_public)
    req=SubscriptionCreateRequest(subscription_id='reviews-a-b',producer_instance_id='reviewer-a',realm_id='pilot:team-alpha',
      scope_ids=['pilot:shared-research'],record_kinds=['contribution_review_receipt'],release_ceiling='internal',purpose='Synthetic review exchange')
    bob.request('POST','/api/v1/subscriptions',req,SubscriptionReceipt)
    sub=FederationSubscription(subscription_id='reviews-a-b',producer_instance_id='reviewer-a',scope_ids=['pilot:shared-research'],
      record_kinds=['contribution_review_receipt'],change_kinds=['upsert'],maximum_release_level='internal',
      realm_id='pilot:team-alpha',audience='team',trusted_instance_ids=['reviewer-a'],auto_accept=False)
    sp=p/'sub.json';sp.write_text(sub.model_dump_json())
    contribution=json.loads((root/'examples/synthetic-contribution.json').read_text());cp=p/'contribution.json';cp.write_text(json.dumps(contribution))
    local=p/'alice';local.mkdir(mode=0o700);ledger=p/'bob';ledger.mkdir(mode=0o700);q=p/'quarantine';q.mkdir(mode=0o700)
    one=r.record(local,contribution,'alice','assistant-a','accept','Looks good.')
    r.record(ledger,contribution,'bob','assistant-b','reject','Needs work.')
    key=p/'key';key.write_text(alice_key);key.chmod(0o600);pub=p/'pub';pub.write_text(alice_public)
    out=p/'out.json';prepare(local/(one['receipt_id']+'.json'),cp,sp,key,'key-a',out,release='internal')
    bundle=FederationChangeBundle.model_validate_json(out.read_text())
    self.assertTrue(_submit_bundle(alice,bundle).accepted)
    page=bob.request('POST','/api/v1/change-bundles/pull',ChangeBundlePullRequest(subscription_id='reviews-a-b',limit=10),ChangeBundlePage)
    self.assertEqual(len(page.bundles),1)
    incoming=p/'pulled.json';incoming.write_text(page.bundles[0].model_dump_json())
    result=receive(incoming,cp,sp,pub,'key-a',q,ledger)
    self.assertTrue(result['summary']['conflict'])
    self.assertEqual(len(result['summary']['active_receipts']),2)
    self.assertTrue(Path(result['quarantine_path']).is_file())
    # Pull again before acknowledgement and confirm the record is still available.
    replay=bob.request('POST','/api/v1/change-bundles/pull',ChangeBundlePullRequest(subscription_id='reviews-a-b',limit=10),ChangeBundlePage)
    self.assertEqual(len(replay.bundles),1)
   finally:
    _stop_server(server,thread)

if __name__=='__main__':unittest.main()
