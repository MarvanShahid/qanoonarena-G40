import unittest
from types import SimpleNamespace

from agent.cite_check import check


class CitationCheckTests(unittest.TestCase):
    def test_flags_ungrounded_citations_without_changing_answer(self):
        answer = SimpleNamespace(citations=["PPC-302", "PPC-303"])

        checked, flags = check(answer, {"PPC-302@chunk-1"}, corpus=None)

        self.assertIs(checked, answer)
        self.assertEqual(flags["ungrounded"], ["PPC-303"])
        self.assertEqual(flags["n_ungrounded"], 1)
        self.assertEqual(flags["action"], "flagged")


if __name__ == "__main__":
    unittest.main()
