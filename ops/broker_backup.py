#!/usr/bin/env python3
"""Back up a synthetic broker with SQLite online backup; restore only to an empty new directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys

FILES = ('broker.sqlite3','auth.json','operator.token','alice.token','bob.token')

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()

def safe_dir(path, create=False):
    path=Path(path)
    if path.is_symlink(): raise ValueError('directory must not be a symlink')
    if create:
        path.mkdir(mode=0o700,parents=False,exist_ok=False)
    if not path.is_dir() or (path.stat().st_mode & 0o077): raise ValueError('directory must exist and be private (mode 0700 or stricter)')
    return path.resolve()

def check_db(path):
    db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        rows=db.execute('PRAGMA integrity_check').fetchall()
        if rows!=[('ok',)]: raise ValueError('SQLite integrity check failed')
    finally: db.close()

def backup(source,dest):
    source=safe_dir(source); dest=safe_dir(dest,True)
    available=[name for name in FILES if (source/name).is_file() and not (source/name).is_symlink()]
    if 'broker.sqlite3' not in available or 'auth.json' not in available: raise ValueError('broker database and auth map required')
    db=sqlite3.connect((source/'broker.sqlite3').as_uri()+'?mode=ro',uri=True)
    out=sqlite3.connect(dest/'broker.sqlite3')
    try: db.backup(out); out.commit()
    finally: out.close(); db.close()
    os.chmod(dest/'broker.sqlite3',0o600); check_db(dest/'broker.sqlite3')
    for name in available:
        if name=='broker.sqlite3':continue
        fd=os.open(dest/name, os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb') as f:f.write((source/name).read_bytes())
    manifest={'version':1,'files':{name:digest(dest/name) for name in available}}
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    os.chmod(dest/'manifest.json',0o600)
    print('Backup written to',dest)

def restore(source,dest):
    source=safe_dir(source)
    manifest=json.loads((source/'manifest.json').read_text())
    files=manifest.get('files',{})
    if manifest.get('version')!=1 or not isinstance(files,dict) or not {'broker.sqlite3','auth.json'}<=set(files) or not set(files)<=set(FILES): raise ValueError('invalid manifest')
    for name,value in files.items():
        p=source/name
        if p.is_symlink() or not p.is_file() or digest(p)!=value:raise ValueError('missing or changed backup file: '+name)
    check_db(source/'broker.sqlite3')
    dest=safe_dir(dest,True)
    for name in files:
        fd=os.open(dest/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb') as f:f.write((source/name).read_bytes())
    check_db(dest/'broker.sqlite3')
    print('Restored into new directory',dest,'— running broker not modified')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('operation',choices=('backup','restore'));p.add_argument('source');p.add_argument('destination')
    a=p.parse_args()
    try:(backup if a.operation=='backup' else restore)(a.source,a.destination)
    except (OSError, ValueError, sqlite3.Error, json.JSONDecodeError) as e:
        print('Error:',e,file=sys.stderr);sys.exit(1)
if __name__=='__main__':main()
