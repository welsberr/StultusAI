import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
SCRIPT = Path(__file__).resolve().parents[1] / "stultusai.py"
class Workflow(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)
    def test_capture_close_reopen_and_preserve(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "research"
            self.assertEqual(self.run_cli("init", root).returncode, 0)
            n = self.run_cli("note", root, "Check the source", "--source", "paper.pdf", "--locator", "p. 4").stdout.strip()
            self.assertIn(n, self.run_cli("inbox", root).stdout)
            self.assertEqual(self.run_cli("respond", root, n, "Resolved", "--close").returncode, 0)
            self.assertNotIn(n, self.run_cli("inbox", root).stdout)
            self.run_cli("respond", root, n, "New evidence")
            self.assertIn(n, self.run_cli("inbox", root).stdout)
            data = json.loads((root / "notes" / (n + ".json")).read_text())
            self.assertEqual(len(data["events"]), 2)
            self.assertEqual(data["locator"], "p. 4")
            self.assertNotEqual(self.run_cli("init", root).returncode, 0)
            self.assertNotEqual(self.run_cli("respond", root, "../outside", "x").returncode, 0)
if __name__ == "__main__":
    unittest.main()
