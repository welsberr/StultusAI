#!/usr/bin/env python3
"""Local research workspace and field notes."""
import argparse
import datetime
import json
import secrets
import subprocess
import sys
from pathlib import Path

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("init"); q.add_argument("path")
    q = sub.add_parser("note"); q.add_argument("path"); q.add_argument("text"); q.add_argument("--source", default=""); q.add_argument("--locator", default=""); q.add_argument("--quote", default="")
    q = sub.add_parser("inbox"); q.add_argument("path")
    q = sub.add_parser("respond"); q.add_argument("path"); q.add_argument("id"); q.add_argument("text"); q.add_argument("--close", action="store_true")
    q = sub.add_parser("serve"); q.add_argument("path"); q.add_argument("--port", type=int, default=0); q.add_argument("--no-browser", action="store_true")
    q = sub.add_parser("recall"); q.add_argument("path"); q.add_argument("query"); q.add_argument("--limit", type=int, default=5)
    q = sub.add_parser("claimwright"); q.add_argument("path"); q.add_argument("action", choices=["check", "publication"]); q.add_argument("arguments", nargs=argparse.REMAINDER)
    q = sub.add_parser("action-add"); q.add_argument("path"); q.add_argument("json_file", help="JSON file or - for stdin")
    q = sub.add_parser("action-inbox"); q.add_argument("path"); q.add_argument("--all", action="store_true")
    q = sub.add_parser("action-status"); q.add_argument("path"); q.add_argument("id"); q.add_argument("status", choices=["open","deferred","done","dismissed"]); q.add_argument("note"); q.add_argument("--choice", default="")
    q = sub.add_parser("broker", help="Read broker capabilities or receive into verified quarantine")
    q.add_argument("path")
    b = q.add_subparsers(dest="broker_action", required=True)
    b.add_parser("info")
    d = b.add_parser("catalog-discover")
    d.add_argument("--query", default=""); d.add_argument("--realm", required=True); d.add_argument("--scope", required=True)
    d.add_argument("--limit", type=int, default=20)
    d = b.add_parser("bundle-pull")
    d.add_argument("--subscription", required=True); d.add_argument("--local-subscription", required=True)
    d.add_argument("--verification-key-file", required=True); d.add_argument("--key-id", required=True)
    d.add_argument("--after-cursor", default="")
    a = p.parse_args(); root = Path(a.path)
    notes = root / "notes"
    if a.cmd == "init":
        root.mkdir(parents=True, exist_ok=True)
        if any(root.iterdir()): p.error("workspace must be empty")
        for d in ("notes", "sources", "claims", "reviews", "editions", "experiments", "deliverables", "private"):
            (root / d).mkdir()
        (root / ".gitignore").write_text("private/\nnotes/\nsources/\nexperiments/\naction-items/\nstultusai.local.json\n")
        (root / "stultusai.example.json").write_text(json.dumps({"groundrecall_command":"groundrecall","groundrecall_workspace":"/path/to/groundrecall-workspace","claimwright_checkout":"/path/to/ClaimWright","cargo_command":"cargo","broker_command":"groundrecall-broker","broker_url":"https://broker.example.invalid","broker_token_file":"/path/to/private/token"}, indent=2)+"\n")
        (root / "PROJECT.md").write_text("# Research project\n\nQuestion: \n\nScope and target: \n\nCurrent edition: \n\nNext decision: \n")
        (root / "claims" / "TEMPLATE.md").write_text("# Claim\n\nStatement and scope:\n\nAssumptions:\n\nSource and access level:\n\nEvidence and checks:\n\nRivals and limits:\n\nStatus: exploratory\n")
        print("Created", root)
        return
    if not (root / "PROJECT.md").is_file(): p.error("not a StultusAI workspace")
    notes.mkdir(exist_ok=True)
    if a.cmd.startswith("action-"):
        import action_items
        directory = root / "action-items"
        try:
            if a.cmd == "action-add":
                data = json.load(sys.stdin) if a.json_file == "-" else json.loads(Path(a.json_file).read_text(encoding="utf-8"))
                print(json.dumps(action_items.create(directory, data), ensure_ascii=False))
            elif a.cmd == "action-inbox":
                print(json.dumps([x for x in action_items.read_all(directory) if a.all or x["status"] in ("open", "deferred")], ensure_ascii=False, indent=2))
            else:
                print(json.dumps(action_items.disposition(directory, a.id, a.status, a.note, a.choice), ensure_ascii=False))
        except (ValueError, OSError, KeyError, json.JSONDecodeError) as e:
            p.error(str(e))
        return
    if a.cmd == "serve":
        from reader import serve
        serve(root, a.port, not a.no_browser)
        return
    if a.cmd == "broker":
        import broker_adapter
        config_file = root / "stultusai.local.json"
        if not config_file.is_file(): p.error("copy stultusai.example.json to stultusai.local.json and configure broker settings")
        try:
            config = json.loads(config_file.read_text(encoding="utf-8"))
            sys.exit(broker_adapter.run(root, config, a))
        except (ValueError, OSError, json.JSONDecodeError) as e:
            p.error(str(e))
    if a.cmd in ("recall", "claimwright"):
        config_file = root / "stultusai.local.json"
        if not config_file.is_file(): p.error("copy stultusai.example.json to stultusai.local.json and configure the tool paths")
        config = json.loads(config_file.read_text(encoding="utf-8"))
        if a.cmd == "recall":
            if a.limit < 1 or a.limit > 100: p.error("limit must be between 1 and 100")
            argv = [config.get("groundrecall_command", "groundrecall"), "index", config["groundrecall_workspace"], a.query, "--scope", "unified", "--limit", str(a.limit)]
            cwd = None
        else:
            checkout = Path(config["claimwright_checkout"]).expanduser().resolve()
            if not (checkout / "tools/claimwright/Cargo.toml").is_file(): p.error("ClaimWright checkout not found")
            if a.action == "check" and a.arguments: p.error("check takes no extra arguments")
            if a.action == "publication" and not a.arguments: p.error("supply ClaimWright publication arguments")
            argv = [config.get("cargo_command", "cargo"), "run", "--manifest-path", str(checkout / "tools/claimwright/Cargo.toml"), "--", a.action] + (["."] if a.action == "check" else a.arguments)
            cwd = checkout
        try:
            result = subprocess.run(argv, cwd=cwd, check=False)
        except OSError as e:
            p.error(str(e))
        sys.exit(result.returncode)
    if a.cmd == "note":
        ident = secrets.token_hex(8); f = notes / (ident + ".json")
        obj = {"id": ident, "created": datetime.datetime.now(datetime.timezone.utc).isoformat(), "text": a.text, "source": a.source, "locator": a.locator, "quote": a.quote, "events": []}
        with f.open("x", encoding="utf-8") as out: json.dump(obj, out, indent=2, ensure_ascii=False); out.write("\n")
        print(ident); return
    if a.cmd == "inbox":
        for f in sorted(notes.glob("*.json")):
            obj = json.loads(f.read_text()); events = obj.get("events", [])
            if not events or not events[-1].get("closed", False):
                print(f"{obj['id']} | {obj['text']} | {obj['source']} {obj['locator']}")
        return
    if len(a.id) != 16 or any(c not in "0123456789abcdef" for c in a.id): p.error("invalid note id")
    f = notes / (a.id + ".json")
    if not f.is_file(): p.error("unknown note id")
    obj = json.loads(f.read_text()); obj["events"].append({"time": datetime.datetime.now(datetime.timezone.utc).isoformat(), "text": a.text, "closed": a.close})
    f.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    print(a.id, "closed" if a.close else "open")

if __name__ == "__main__":
    main()
