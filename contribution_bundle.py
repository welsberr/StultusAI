#!/usr/bin/env python3
"""Prepare one StultusAI contribution as a GroundRecall change bundle.

This program performs no network request, publication, acknowledgement or promotion.
Install GroundRecall in the Python environment used to run it.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile

from federation_records import validate, encode

def prepare(manifest, subscription, private_key, key_id, output, *, scope_id="", policy_plugins=None, requester_id=""):
    from groundrecall.change_feed import FederationSubscription, build_incremental_change_bundle
    from groundrecall.models import ContributionRecord
    from groundrecall.store import GroundRecallStore

    data=validate(json.loads(Path(manifest).read_text(encoding='utf-8')))
    sub=FederationSubscription.model_validate_json(Path(subscription).read_text(encoding='utf-8'))
    if not sub.active or not sub.producer_instance_id or not sub.subscription_id:
        raise ValueError('active subscription and producer required')
    if not scope_id:
        if len(sub.scope_ids)!=1: raise ValueError('specify a scope when the subscription does not name exactly one')
        scope_id=sub.scope_ids[0]
    if not scope_id.strip() or (sub.scope_ids and scope_id not in sub.scope_ids):
        raise ValueError('scope is outside the subscription')
    if sub.cursor:
        raise ValueError('this one-record export uses a fresh temporary store and requires an empty cursor')
    if (sub.record_kinds and 'contribution' not in sub.record_kinds) or (sub.change_kinds and 'upsert' not in sub.change_kinds):
        raise ValueError('subscription must permit contribution and upsert')
    from groundrecall.catalog import _RELEASE_RANK
    if data['release'] not in _RELEASE_RANK or sub.maximum_release_level not in _RELEASE_RANK or _RELEASE_RANK[data['release']]>_RELEASE_RANK[sub.maximum_release_level]:
        raise ValueError('release exceeds subscription ceiling')
    key=Path(private_key)
    if key.is_symlink() or not key.is_file() or key.stat().st_uid != os.getuid() or stat.S_IMODE(key.stat().st_mode)&0o077:
        raise ValueError('private key must be an owned regular file with mode 0600 or stricter')
    if not key_id.strip(): raise ValueError('key identifier required')
    digest=hashlib.sha256(encode(data)).hexdigest()
    record=ContributionRecord(contribution_id=data['id'],origin_instance_id=sub.producer_instance_id,
        contributor_id=data['human'],destination_scope_id=scope_id,
        contribution_intent='research proposal',contributed_record_ids=[data['id']],
        contributed_content_hashes=[digest],proposed_release_level=data['release'],
        release_level=data['release'],state='proposed',current_status='draft',
        metadata={'realm_id':sub.realm_id,'replication_audience':sub.audience or 'device_local',
                  'origin_instance_id':sub.producer_instance_id,'stultusai_manifest':data})
    # Isolate the one outgoing proposal from every existing personal store.
    with tempfile.TemporaryDirectory(prefix='stultusai-contribution-') as tmp:
        store=GroundRecallStore(Path(tmp)/'store')
        store.save_contribution(record)
        bundle=build_incremental_change_bundle(Path(tmp)/'store',sub,signing_key=key.read_bytes(),
                                               key_id=key_id,signature_algorithm='ed25519',
                                               policy_plugins_path=policy_plugins, requester_id=requester_id)
        if len(bundle.events)!=1 or bundle.events[0].record_kind!='contribution':
            raise ValueError('subscription did not select exactly the intended contribution')
        payload=(json.dumps(bundle.model_dump(mode='json'),ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
    fd=os.open(output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(payload)
    return bundle.manifest.bundle_id

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('manifest','subscription','private_key','key_id','output'):p.add_argument(name)
    p.add_argument('--scope', default='', help='Destination scope, required if subscription does not specify exactly one')
    p.add_argument('--policy-plugins', help='GroundRecall policy plugin configuration, if applicable')
    p.add_argument('--requester-id', default='', help='Principal used in GroundRecall policy evaluation')
    a=p.parse_args()
    try:
        bundle_id=prepare(a.manifest,a.subscription,a.private_key,a.key_id,a.output,scope_id=a.scope,policy_plugins=a.policy_plugins,requester_id=a.requester_id)
        print('Prepared bundle',bundle_id,'locally. No content was sent or promoted.')
    except (ImportError,ValueError,OSError,TypeError) as e:
        print('Cannot prepare bundle:',e,file=sys.stderr);return 2
    return 0

if __name__=='__main__':sys.exit(main())
