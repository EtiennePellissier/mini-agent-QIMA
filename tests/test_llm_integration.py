import os
import unittest

from qima_quality.pipeline import (
    MIN_EXTRACTION_CONFIDENCE,
    OpenAICompatibleExtractor,
    classify_defects,
)


LIVE_LLM_TESTS_ENABLED = os.getenv("RUN_LLM_INTEGRATION_TESTS") == "1"
API_KEY = os.getenv("OPENAI_API_KEY", "")


@unittest.skipUnless(
    LIVE_LLM_TESTS_ENABLED and API_KEY,
    "Set RUN_LLM_INTEGRATION_TESTS=1 and OPENAI_API_KEY to run the live LLM test.",
)
class LiveLLMIntegrationTests(unittest.TestCase):
    def test_extracts_counts_and_applies_quality_thresholds(self):
        extractor = OpenAICompatibleExtractor(
            api_key=API_KEY,
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            endpoint=os.getenv(
                "OPENAI_BASE_URL",
                "https://api.openai.com/v1/chat/completions",
            ),
            timeout=45,
        )
        result = extractor.extract(
            {
                "major_defects_comments": (
                    "Exactly 17 products failed the safety inspection."
                ),
                "minor_defects_comments": (
                    "Exactly 4 products had cosmetic scratches."
                ),
            }
        )

        self.assertEqual(result.major_defects.count, 17)
        self.assertEqual(result.minor_defects.count, 4)
        self.assertTrue(result.major_defects.explanation)
        self.assertTrue(result.minor_defects.explanation)

        decision = classify_defects(1000, result)
        if min(
            result.major_defects.confidence,
            result.minor_defects.confidence,
        ) < MIN_EXTRACTION_CONFIDENCE:
            self.assertEqual(decision.status, "manual_review")
        else:
            self.assertEqual(decision.status, "alert")
            self.assertEqual(len(decision.reasons), 1)
            self.assertIn("Major defects", decision.reasons[0])


if __name__ == "__main__":
    unittest.main()
