import copy, json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import review_receipts as r

def contribution():
    return {"schema_version":"stultusai.contribution.v1","id":"c1","project":"p",
            "human":"alice","assistant":"model-a","claim":"A","state":"exploratory",
            "release":"internal","source_refs":[{"reference":"synthetic:1","access":"unverified","locator":"1"}],
            "revision":"r1","limitations":"Synthetic"}
class ReviewReceipts(unittest.TestCase):
    def test_conflicts_are_not_overwritten_or_promoted(self):
        with tempfile.TemporaryDirectory() as d:
            a=r.record(d,contribution(),"alice","model-a","accept","I checked it.")
            b=r.record(d,contribution(),"bob","model-b","reject","This part fails.")
            out=r.summarize(d,contribution())
            self.assertTrue(out["conflict"])
            self.assertTrue(out["different_decisions"])
            self.assertEqual({x["receipt_id"] for x in out["active_receipts"]},{a["receipt_id"],b["receipt_id"]})
            self.assertIn("No acceptance",out["statement"])
            new=r.record(d,contribution(),"bob","model-b","accept","Correction.",b["receipt_id"])
            out=r.summarize(d,contribution())
            self.assertFalse(out["conflict"])
            self.assertEqual(out["all_receipts"],3)
            self.assertNotIn(b["receipt_id"],[x["receipt_id"] for x in out["active_receipts"]])
            self.assertTrue((Path(d)/(b["receipt_id"]+".json")).exists())
            with self.assertRaises(ValueError):
                r.record(d,contribution(),"alice","model-a","defer","Cannot revise Bob.",new["receipt_id"])
    def test_forked_reviews_are_unresolved_even_if_decisions_match(self):
        with tempfile.TemporaryDirectory() as d:
            a=r.record(d,contribution(),"alice","model-a","defer","Initial.")
            r.record(d,contribution(),"alice","model-a","accept","One branch.",a["receipt_id"])
            r.record(d,contribution(),"alice","model-a","accept","Parallel branch.",a["receipt_id"])
            out=r.summarize(d,contribution())
            self.assertTrue(out["conflict"])
            self.assertFalse(out["different_decisions"])
            self.assertEqual(len(out["concurrent_review_branches"]["alice"]),2)
    def test_versions_are_separate_and_supersession_is_checked(self):
        with tempfile.TemporaryDirectory() as d:
            a=r.record(d,contribution(),"alice","model-a","accept","Earlier.")
            new=copy.deepcopy(contribution());new["claim"]="B";new["revision"]="r2"
            self.assertEqual(r.summarize(d,new)["active_receipts"],[])
            with self.assertRaises(ValueError):
                r.record(d,new,"alice","model-a","accept","Wrong version.",a["receipt_id"])
            b=r.record(d,new,"alice","model-a","reject","New issue.")
            self.assertFalse(r.summarize(d,new)["conflict"])
            self.assertNotEqual(a["content_sha256"],b["content_sha256"])
    def test_invalid_history_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            r.record(d,contribution(),"alice","model-a","accept","Fine")
            p=next(Path(d).glob("*.json"));saved=json.loads(p.read_text());saved["supersedes"]="missing"
            p.write_text(json.dumps(saved))
            with self.assertRaises(ValueError):r.summarize(d,contribution())
    def test_non_private_directory_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"public";p.mkdir(mode=0o755);p.chmod(0o755)
            with self.assertRaises(ValueError):r.record(p,contribution(),"a","model","defer","Reason")
if __name__=="__main__":unittest.main()
