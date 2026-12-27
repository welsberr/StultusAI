#!/usr/bin/env python3
"""Record attributed local reviews and expose disagreements.

These receipts are local declarations. They do not authorize sharing or change
GroundRecall's contribution lifecycle.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys

import federation_records

VERSION = "stultusai.review-receipt.v1"
DECISIONS = {"accept", "reject", "request-changes", "defer"}

def content_hash(contribution):
    return hashlib.sha256(federation_records.encode(contribution)).hexdigest()

def validate_receipt(r):
    required = {"schema_version", "receipt_id", "project", "contribution_id",
                "content_sha256", "reviewer_id", "assistant_id", "decision",
                "rationale", "reviewed_at", "supersedes"}
    if not isinstance(r, dict) or set(r) != required or r["schema_version"] != VERSION:
        raise ValueError("invalid receipt schema")
    for k in required - {"schema_version", "decision", "supersedes", "content_sha256"}:
        if not isinstance(r[k], str) or not r[k].strip() or len(r[k]) > 8000:
            raise ValueError("invalid " + k)
    if (not isinstance(r["content_sha256"],str) or len(r["content_sha256"]) != 64 or
            any(c not in "0123456789abcdef" for c in r["content_sha256"])):
        raise ValueError("invalid contribution digest")
    if r["decision"] not in DECISIONS:
        raise ValueError("invalid decision")
    if not isinstance(r["supersedes"], str) or len(r["supersedes"]) > 128:
        raise ValueError("invalid superseded receipt")
    return r

def read_ledger(directory):
    path = Path(directory)
    if not path.exists():
        return []
    if path.is_symlink() or not path.is_dir():
        raise ValueError("ledger must be a directory")
    records, ids = [], set()
    for f in sorted(path.glob("*.json")):
        if f.is_symlink() or not f.is_file() or f.stat().st_size > 200000:
            raise ValueError("invalid receipt file")
        r = validate_receipt(json.loads(f.read_text(encoding="utf-8")))
        if r["receipt_id"] != f.stem or r["receipt_id"] in ids:
            raise ValueError("receipt ID does not match filename")
        ids.add(r["receipt_id"]); records.append(r)
    lookup = {r["receipt_id"]:r for r in records}
    for r in records:
        if r["supersedes"]:
            previous = lookup.get(r["supersedes"])
            if previous is None or any(previous[k] != r[k] for k in
                    ("project", "contribution_id", "content_sha256", "reviewer_id")):
                raise ValueError("invalid supersession")
            if previous["receipt_id"] == r["receipt_id"]:
                raise ValueError("self-supersession")
    # Ensure corrupted external data cannot create a cyclic history.
    for r in records:
        seen = set(); current = r
        while current["supersedes"]:
            if current["receipt_id"] in seen:
                raise ValueError("cyclic supersession")
            seen.add(current["receipt_id"]); current = lookup[current["supersedes"]]
    return records

def record(directory, contribution, reviewer_id, assistant_id, decision, rationale, supersedes=""):
    c = federation_records.validate(contribution)
    if not all(isinstance(v,str) and v.strip() for v in (reviewer_id, assistant_id, rationale)):
        raise ValueError("reviewer, assistant and rationale are required")
    if decision not in DECISIONS:
        raise ValueError("invalid decision")
    path = Path(directory)
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink() or not path.is_dir():
        raise ValueError("ledger must be a directory")
    if path.stat().st_mode & 0o077:
        raise ValueError("ledger directory must be private")
    previous = read_ledger(path)
    digest = content_hash(c)
    if supersedes:
        prior = next((r for r in previous if r["receipt_id"] == supersedes),None)
        if prior is None or (prior["project"],prior["contribution_id"],prior["content_sha256"],prior["reviewer_id"]) != (c["project"],c["id"],digest,reviewer_id):
            raise ValueError("supersession must refer to this reviewer's receipt for this version")
    r = validate_receipt({"schema_version":VERSION,"receipt_id":secrets.token_hex(16),
        "project":c["project"],"contribution_id":c["id"],"content_sha256":digest,
        "reviewer_id":reviewer_id,"assistant_id":assistant_id,"decision":decision,
        "rationale":rationale,"reviewed_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "supersedes":supersedes})
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    tmp = path/(".pending-"+secrets.token_hex(16))
    target = path/(r["receipt_id"]+".json")
    fd = os.open(tmp,flags,0o600)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as out:
            json.dump(r,out,ensure_ascii=False,sort_keys=True,indent=2)
            out.write("\n");out.flush();os.fsync(out.fileno())
        # Only publish the complete file; a second writer cannot replace it.
        os.link(tmp,target)
    finally:
        tmp.unlink(missing_ok=True)
    return r

def summarize(directory, contribution):
    c = federation_records.validate(contribution)
    digest = content_hash(c)
    records = [r for r in read_ledger(directory)
               if (r["project"],r["contribution_id"],r["content_sha256"]) == (c["project"],c["id"],digest)]
    superseded = {r["supersedes"] for r in records if r["supersedes"]}
    active = sorted([r for r in records if r["receipt_id"] not in superseded], key=lambda r:r["receipt_id"])
    decisions = sorted({r["decision"] for r in active})
    reviewers = {}
    for r in active:
        reviewers.setdefault(r["reviewer_id"],[]).append(r["receipt_id"])
    forks = {k:v for k,v in reviewers.items() if len(v)>1}
    return {"project":c["project"],"contribution_id":c["id"],"content_sha256":digest,
            "active_receipts":active,"all_receipts":len(records),
            "different_decisions":len(decisions)>1,"concurrent_review_branches":forks,
            "conflict":len(decisions)>1 or bool(forks),
            "statement":"Local review summary only. No acceptance, sharing or promotion is implied."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    q=sub.add_parser("record");q.add_argument("ledger");q.add_argument("contribution")
    q.add_argument("--reviewer",required=True);q.add_argument("--assistant",required=True)
    q.add_argument("--decision",required=True,choices=sorted(DECISIONS))
    q.add_argument("--rationale",required=True);q.add_argument("--supersedes",default="")
    q=sub.add_parser("summarize");q.add_argument("ledger");q.add_argument("contribution")
    a=p.parse_args()
    try:
        path=Path(a.contribution)
        if path.stat().st_size>200000:raise ValueError("contribution exceeds 200 KB")
        c=json.loads(path.read_text(encoding="utf-8"))
        out=record(a.ledger,c,a.reviewer,a.assistant,a.decision,a.rationale,a.supersedes) if a.cmd=="record" else summarize(a.ledger,c)
        print(json.dumps(out,ensure_ascii=False,indent=2))
    except (ValueError,OSError,TypeError,KeyError,json.JSONDecodeError) as exc:
        print(str(exc),file=sys.stderr);return 2
    return 0
if __name__=="__main__":sys.exit(main())
