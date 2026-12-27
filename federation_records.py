#!/usr/bin/env python3
"""Create and inspect local research contribution manifests.

Manifests are proposals. This utility does not transmit, approve or promote them.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

VERSION = 'stultusai.contribution.v1'
STATES = {'exploratory', 'supported', 'contested', 'contradicted'}
RELEASES = {'public', 'internal', 'confidential', 'private'}

def validate(data):
    if not isinstance(data, dict):
        raise ValueError('manifest must be an object')
    allowed = {'schema_version', 'id', 'project', 'human', 'assistant', 'claim',
               'state', 'release', 'source_refs', 'revision', 'limitations'}
    if set(data) != allowed:
        raise ValueError('manifest fields do not match version 1')
    if data['schema_version'] != VERSION:
        raise ValueError('unsupported manifest version')
    for key in ('id','project','human','assistant','claim','revision','limitations'):
        if not isinstance(data[key], str) or not data[key].strip() or len(data[key]) > 8000:
            raise ValueError('invalid '+key)
    if data['state'] not in STATES or data['release'] not in RELEASES:
        raise ValueError('invalid state or release')
    refs = data['source_refs']
    if not isinstance(refs, list) or not refs or len(refs)>100:
        raise ValueError('at least one source reference is required')
    for ref in refs:
        if not isinstance(ref, dict) or set(ref) != {'reference','access','locator'}:
            raise ValueError('invalid source reference fields')
        if not all(isinstance(ref[k],str) and ref[k].strip() and len(ref[k])<=2000 for k in ref):
            raise ValueError('source reference fields must be nonempty')
        if ref['access'] not in ('metadata','abstract','full-text','original-data','unverified'):
            raise ValueError('invalid source access')
    return data

def encode(data):
    return (json.dumps(validate(data), ensure_ascii=False, sort_keys=True, indent=2)+'\n').encode()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    p=sub.add_parser('prepare');p.add_argument('input');p.add_argument('output')
    p=sub.add_parser('preview');p.add_argument('input')
    args=parser.parse_args()
    try:
        raw=Path(args.input).read_bytes()
        if len(raw)>200000: raise ValueError('manifest exceeds 200 KB')
        data=validate(json.loads(raw))
        payload=encode(data)
        if args.cmd=='prepare':
            # Never overwrite an earlier proposal or follow an existing symlink.
            with Path(args.output).open('xb') as out: out.write(payload)
            print('Prepared', args.output)
        else:
            print(payload.decode(),end='')
            print('SHA-256:',hashlib.sha256(payload).hexdigest())
            print('Local preview only. No content sent, approved or promoted.')
    except (ValueError, OSError, TypeError, json.JSONDecodeError) as exc:
        print(str(exc),file=sys.stderr);return 2
    return 0
if __name__=='__main__': sys.exit(main())
