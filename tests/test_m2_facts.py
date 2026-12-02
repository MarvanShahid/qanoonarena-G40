import unittest
from datetime import datetime, timedelta, timezone

from agent.memory.m2_facts import FactMemory, _score


def count_tokens(text):
    return len(text.split())


class FactMemoryTests(unittest.TestCase):
    def setUp(self):
        self.memory = FactMemory()
        self.memory.reset("case-1")

    def test_extracts_case_facts_from_user_messages(self):
        written = self.memory.write(
            "case-1",
            1,
            "I need help with a matter about care to be taken by bailee. It happened on 4 March 2025.",
            None,
            {"hits": [{"text": "must not be memorized"}]},
        )
        self.memory.write("case-1", 2, "The other person involved is my brother-in-law.", None, {})
        self.memory.write("case-1", 3, "This concerns section 151 of the Contract Act, 1872.", None, {})

        self.assertEqual({fact["type"] for fact in written}, {"date", "offence"})
        values = {fact["value"] for fact in self.memory.facts["case-1"]}
        self.assertIn("2025-03-04", values)
        self.assertIn("care to be taken by bailee", values)
        self.assertIn("my brother-in-law", values)
        self.assertIn("CA-151", values)
        self.assertNotIn("must not be memorized", " ".join(values))

    def test_correction_replaces_previous_date(self):
        self.memory.write("case-1", 1, "It happened on 3 March 2025.", None, {})
        written = self.memory.write(
            "case-1", 2, "Sorry, the date is 5 March 2025, not 3 March 2025.", None, {}
        )

        dates = [fact["value"] for fact in self.memory.facts["case-1"] if fact["type"] == "date"]
        self.assertEqual(dates, ["2025-03-05"])
        self.assertEqual(written[0]["action"], "corrected")

    def test_correction_with_not_but_uses_value_after_but(self):
        self.memory.write("case-1", 1, "It happened on 3 March 2025.", None, {})
        self.memory.write(
            "case-1", 2, "The date was not 3 March 2025 but 5 March 2025.", None, {}
        )

        dates = [fact["value"] for fact in self.memory.facts["case-1"] if fact["type"] == "date"]
        self.assertEqual(dates, ["2025-03-05"])

    def test_read_respects_token_budget_and_adds_retrieval_hint(self):
        self.memory.write("case-1", 1, "The matter is about theft.", None, {})
        self.memory.write("case-1", 2, "It happened on 3 March 2025.", None, {})
        self.memory.write("case-1", 3, "Section 379 of the Pakistan Penal Code applies.", None, {})

        result = self.memory.read("case-1", "Which section applies to the theft?", 18, count_tokens)

        self.assertLessEqual(count_tokens(result.text), 18)
        self.assertTrue(result.items)
        self.assertTrue(result.retrieval_hint)
        self.assertEqual(result.doc_ids, [])

    def test_scoring_uses_equal_weight_recency_importance_and_cosine(self):
        now = datetime.now(timezone.utc)
        fact = {
            "value": "theft robbery",
            "importance": 9,
            "last_accessed_at": (now - timedelta(hours=24)).isoformat(),
        }

        score = _score(fact, "theft case", now)

        self.assertAlmostEqual(score, (0.99 ** 24) + 0.9 + 0.5, places=6)

    def test_reset_clears_only_the_requested_session(self):
        self.memory.write("case-1", 1, "It happened on 3 March 2025.", None, {})
        self.memory.write("case-2", 1, "It happened on 4 March 2025.", None, {})

        self.memory.reset("case-1")

        self.assertEqual(self.memory.facts["case-1"], [])
        self.assertEqual(len(self.memory.facts["case-2"]), 1)


if __name__ == "__main__":
    unittest.main()
