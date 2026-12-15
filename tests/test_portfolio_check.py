import io, os, sys, tempfile, unittest
from contextlib import redirect_stdout
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import portfolio_check as pc

TODAY = date(2026, 5, 4)
EXPORT = os.path.join(ROOT, "jira_export_2026-05-04.csv")
GOLIVE = os.path.join(ROOT, "golive.csv")
GOLDEN = os.path.join(ROOT, "portfolio_check_output_2026-05-04.md")


def report():
    rows = pc.load(EXPORT, TODAY)
    golive = {r["Initiative"]: pc.d(r["Go-live"]) for r in pc.read_csv(GOLIVE, ["Initiative", "Go-live"])}
    return pc.build_report(rows, TODAY, golive)


class Golden(unittest.TestCase):
    def test_matches_committed_sample_output(self):
        with open(GOLDEN, encoding="utf-8") as f:
            self.assertEqual(report(), f.read())

    def test_headline_numbers(self):
        self.assertIn("31 findings across 17 of 20 tickets", report())


class Rules(unittest.TestCase):
    def test_partial_progress_ignores_dates(self):
        self.assertIsNone(pc.PARTIAL.search("approved 04/30"))
        self.assertIsNone(pc.PARTIAL.search("see 12/05/2026"))
        self.assertEqual(pc.PARTIAL.search("7 of 10 done").groups(), ("7", "10"))

    def test_duplicate_detection_ignores_case_and_punctuation(self):
        rows = [{"Key": "A-1", "Initiative": "I-1", "Summary": "Pilot, 10 RMs"},
                {"Key": "A-2", "Initiative": "I-1", "Summary": "pilot 10  rms"}]
        self.assertEqual(pc.find_duplicates(rows), {"A-2": "A-1"})

    def test_duplicates_not_chased(self):
        text = report()
        self.assertNotIn("AIV-109 (I-4)", text)

    def test_blocked_ticket_chases_the_blocker(self):
        chase = report().split("## Chase list")[1]
        self.assertIn("AIV-101 (I-1)", chase)
        self.assertIn("holding up AIV-102", chase)
        self.assertNotIn("AIV-102 (I-1)", chase)

    def test_i5_red_i8_not_green(self):
        text = report()
        self.assertIn("| I-5 | RED |", text)
        self.assertNotIn("| I-8 | GREEN |", text)


class Validation(unittest.TestCase):
    def _write(self, content):
        f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8")
        f.write(content); f.close()
        self.addCleanup(os.unlink, f.name)
        return f.name

    def test_missing_column(self):
        p = self._write("Key,Summary\nA-1,x\n")
        with self.assertRaises(SystemExit) as cm:
            pc.load(p, TODAY)
        self.assertIn("missing column", str(cm.exception))

    def test_bad_date(self):
        p = self._write("Key,Initiative,Summary,Status,Assignee,Updated,Due date\nA-1,I-1,x,To Do,Bo,04/05/2026,\n")
        with self.assertRaises(SystemExit) as cm:
            pc.load(p, TODAY)
        self.assertIn("YYYY-MM-DD", str(cm.exception))

    def test_unicode_comment_does_not_crash(self):
        p = self._write("Key,Initiative,Summary,Status,Assignee,Updated,Due date,Latest comment\n"
                        "A-1,I-1,x,To Do,Bo,2026-05-01,,caf\u00e9 \u2013 ok\n")
        with redirect_stdout(io.StringIO()):
            pc.main([p, "--today", "2026-05-04"])


if __name__ == "__main__":
    unittest.main()
