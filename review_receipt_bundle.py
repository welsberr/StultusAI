#!/usr/bin/env python3
"""Prepare and receive signed review receipts through GroundRecall change bundles.

Preparing does not transmit. Receiving verifies and quarantines, then records an
attributed local review; neither action approves or promotes a contribution.
"""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

import federation_records
import review_receipts

KIND = 'contribution_review_receipt'

def read_json(path):
    p=Path(path)
    if p.stat().st_size > 4_000_000: raise ValueError('input exceeds 4 MB')
    return json.loads(p.read_text(encoding='utf-8'))

def private_directory(path):
    p=Path(path)
    if p.is_symlink() or not p.is_dir() or p.stat().st_uid != os.getuid() or p.stat().st_mode & 0o077:
        raise ValueError('directory must be owned, private and not a symlink')
    return p

def match(receipt, contribution):
    r=review_receipts.validate_receipt(receipt)
    c=federation_records.validate(contribution)
    if not re.fullmatch(r'[0-9a-f]{32}',r['receipt_id']):
        raise ValueError('invalid receipt identifier')
    if (r['project'],r['contribution_id'],r['content_sha256']) != (c['project'],c['id'],review_receipts.content_hash(c)):
        raise ValueError('receipt does not match contribution version')
    return r

def prepare(receipt_file,contribution_file,subscription_file,private_key,key_id,output,*,release,scope_id='',policy_plugins=None,requester_id=''):
    from groundrecall.change_feed import FederationSubscription, build_incremental_change_bundle
    from groundrecall.catalog import _RELEASE_RANK
    from groundrecall.models import ContributionReviewReceipt
    from groundrecall.store import GroundRecallStore
    receipt=match(read_json(receipt_file),read_json(contribution_file))
    sub=FederationSubscription.model_validate_json(Path(subscription_file).read_text(encoding='utf-8'))
    if not sub.active or not sub.producer_instance_id or not sub.subscription_id or not sub.realm_id or not sub.scope_ids:
        raise ValueError('active subscription, producer, realm and scopes required')
    if not scope_id:
        if len(sub.scope_ids)!=1: raise ValueError('specify a scope when the subscription does not name exactly one')
        scope_id=sub.scope_ids[0]
    if not scope_id.strip() or (sub.scope_ids and scope_id not in sub.scope_ids): raise ValueError('scope is outside subscription')
    if sub.cursor: raise ValueError('one-record export requires an empty cursor')
    if (sub.record_kinds and KIND not in sub.record_kinds) or (sub.change_kinds and 'upsert' not in sub.change_kinds):
        raise ValueError('subscription must permit contribution_review_receipt and upsert')
    if release not in _RELEASE_RANK or sub.maximum_release_level not in _RELEASE_RANK or _RELEASE_RANK[release]>_RELEASE_RANK[sub.maximum_release_level]:
        raise ValueError('receipt release exceeds subscription ceiling')
    key=Path(private_key)
    if key.is_symlink() or not key.is_file() or key.stat().st_uid != os.getuid() or stat.S_IMODE(key.stat().st_mode)&0o077:
        raise ValueError('private key must be an owned regular file with mode 0600 or stricter')
    if not key_id.strip(): raise ValueError('key identifier required')
    record=ContributionReviewReceipt(receipt_id=receipt['receipt_id'],contribution_id=receipt['contribution_id'],
        reviewer_id=receipt['reviewer_id'],decision=receipt['decision'],rationale=receipt['rationale'],
        reviewed_content_hashes=[receipt['content_sha256']],reviewed_at=receipt['reviewed_at'],
        release_level=release,current_status='reviewed',scope_id=scope_id,
        metadata={'realm_id':sub.realm_id,'replication_audience':sub.audience or 'device_local',
                  'origin_instance_id':sub.producer_instance_id,'stultusai_receipt':receipt})
    with tempfile.TemporaryDirectory(prefix='stultusai-receipt-') as temp:
        store=GroundRecallStore(Path(temp)/'store')
        store.save_contribution_review_receipt(record)
        bundle=build_incremental_change_bundle(Path(temp)/'store',sub,signing_key=key.read_bytes(),key_id=key_id,
            signature_algorithm='ed25519',policy_plugins_path=policy_plugins,requester_id=requester_id)
        if len(bundle.events)!=1 or bundle.events[0].record_kind!=KIND:
            raise ValueError('subscription did not select exactly the intended receipt')
        raw=(json.dumps(bundle.model_dump(mode='json'),ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    fd=os.open(output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(raw)
    return bundle.manifest.bundle_id

def receive(bundle_file,contribution_file,subscription_file,verification_key,key_id,quarantine,ledger,*,policy_plugins=None,requester_id=''):
    from groundrecall.change_feed import FederationSubscription, FederationChangeBundle, import_incremental_change_bundle_to_quarantine
    c=federation_records.validate(read_json(contribution_file))
    sub=FederationSubscription.model_validate_json(Path(subscription_file).read_text(encoding='utf-8'))
    if not sub.active or sub.auto_accept or not sub.producer_instance_id or not sub.realm_id or not sub.scope_ids:
        raise ValueError('active, bounded, non-auto-accept subscription required')
    if sub.producer_instance_id not in sub.trusted_instance_ids:
        raise ValueError('producer must be explicitly trusted')
    if (sub.record_kinds and KIND not in sub.record_kinds) or (sub.change_kinds and 'upsert' not in sub.change_kinds):
        raise ValueError('subscription does not permit review receipt upserts')
    q=private_directory(quarantine)
    dest=private_directory(ledger)
    key=Path(verification_key)
    if key.is_symlink() or not key.is_file(): raise ValueError('verification key must be a regular file')
    # Give GroundRecall an isolated destination. Its importer can otherwise
    # overwrite a different bundle with a matching bundle ID.
    target=Path(tempfile.mkdtemp(prefix='verified-',dir=q))
    result=import_incremental_change_bundle_to_quarantine(bundle_file,target,verification_key=key.read_bytes(),
        key_id=key_id,subscription=sub,policy_plugins_path=policy_plugins,requester_id=requester_id)
    if result.decision!='quarantined':
        raise ValueError('GroundRecall rejected the bundle: '+','.join(result.reasons))
    bundle=FederationChangeBundle.model_validate_json(Path(result.quarantine_path).read_text(encoding='utf-8'))
    if len(bundle.events)!=1 or bundle.events[0].record_kind!=KIND or bundle.events[0].event_kind!='upsert':
        raise ValueError('expected exactly one review receipt event')
    event=bundle.events[0]; payload=event.payload
    if (bundle.manifest.producer_instance_id != sub.producer_instance_id or
        event.origin_instance_id != sub.producer_instance_id or event.scope_id not in sub.scope_ids or
        event.realm_id != sub.realm_id):
        raise ValueError('receipt event producer, realm or scope does not match subscription')
    r=match(payload.get('metadata',{}).get('stultusai_receipt'),c)
    if (event.record_id!=r['receipt_id'] or payload.get('receipt_id')!=r['receipt_id'] or
        payload.get('contribution_id')!=r['contribution_id'] or payload.get('reviewer_id')!=r['reviewer_id'] or
        payload.get('decision')!=r['decision'] or payload.get('rationale')!=r['rationale'] or
        payload.get('reviewed_content_hashes')!=[r['content_sha256']] or payload.get('reviewed_at')!=r['reviewed_at']):
        raise ValueError('native receipt does not match embedded review')
    previous=review_receipts.read_ledger(dest)
    if r['supersedes']:
        prior=next((x for x in previous if x['receipt_id']==r['supersedes']),None)
        if prior is None or any(prior[k]!=r[k] for k in ('project','contribution_id','content_sha256','reviewer_id')):
            raise ValueError('superseded receipt missing or inconsistent; retain quarantined bundle for later review')
    data=(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    path=dest/(r['receipt_id']+'.json')
    temp=dest/('.receipt-'+os.urandom(16).hex())
    fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    duplicate=False
    try:
        with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        try:os.link(temp,path)
        except FileExistsError:
            if path.is_symlink() or not path.is_file() or path.read_bytes()!=data:
                raise ValueError('receipt ID already exists with different content')
            duplicate=True
    finally:temp.unlink(missing_ok=True)
    return {'decision':'local-review-recorded','receipt_id':r['receipt_id'],'duplicate':duplicate,
            'quarantine_path':result.quarantine_path,'summary':review_receipts.summarize(dest,c),
            'statement':'The receipt was signature-verified and quarantined. Reviewer identity is self-declared. No broker acknowledgement, contribution acceptance or promotion occurred.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    x=sub.add_parser('prepare')
    for n in ('receipt','contribution','subscription','private_key','key_id','output'):x.add_argument(n)
    x.add_argument('--release',required=True,choices=['public','internal','confidential','private'])
    x.add_argument('--scope',default='')
    x=sub.add_parser('receive')
    for n in ('bundle','contribution','subscription','verification_key','key_id','quarantine','ledger'):x.add_argument(n)
    for x in sub.choices.values():
        x.add_argument('--policy-plugins',default=None);x.add_argument('--requester-id',default='')
    a=p.parse_args()
    try:
        if a.command=='prepare':
            ident=prepare(a.receipt,a.contribution,a.subscription,a.private_key,a.key_id,a.output,release=a.release,scope_id=a.scope,policy_plugins=a.policy_plugins,requester_id=a.requester_id)
            print('Prepared review bundle',ident,'locally; nothing was sent.')
        else:
            print(json.dumps(receive(a.bundle,a.contribution,a.subscription,a.verification_key,a.key_id,a.quarantine,a.ledger,policy_plugins=a.policy_plugins,requester_id=a.requester_id),ensure_ascii=False,indent=2))
    except (ImportError,ValueError,OSError,TypeError,KeyError) as e:
        print('Cannot process review bundle:',e,file=sys.stderr);return 2
    return 0
if __name__=='__main__':sys.exit(main())
