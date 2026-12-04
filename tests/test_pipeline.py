import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from qima_quality.pipeline import (
    CountEstimate,
    ExtractionResult,
    LocalMockExtractor,
    classify_defects,
    parse_count,
    run_pipeline,
)


class CliTests(unittest.TestCase):
    def test_default_provider_is_the_llm(self):
        from qima_quality import cli

        fake_result = {"reports": [], "errors": [], "metrics": {}}
        with (
            patch.dict(
                "os.environ",
                {
                    "OPENAI_API_KEY": "test-key",
                    "QIMA_STAKEHOLDER_EMAIL": "quality-test@example.com",
                },
            ),
            patch.object(cli, "OpenAICompatibleExtractor") as extractor_class,
            patch.object(cli, "run_pipeline", return_value=fake_result) as run_pipeline,
            patch("sys.stdout"),
        ):
            self.assertEqual(cli.main([]), 0)

        extractor_class.assert_called_once()
        self.assertEqual(
            extractor_class.call_args.kwargs["api_key"],
            "test-key",
        )
        self.assertIs(run_pipeline.call_args.args[1], extractor_class.return_value)
        self.assertEqual(
            run_pipeline.call_args.args[2],
            "quality-test@example.com",
        )


class ParseCountTests(unittest.TestCase):
    def test_numeric_and_written_quantities(self):
        examples = {
            "31 units had discoloration.": 31,
            "13 hundred units exhibited misalignment.": 1300,
            "A dozen units had blemishes.": 12,
            "Half a dozen units had loose labels.": 6,
            "A hundred units had cosmetic defects.": 100,
            "A single unit failed inspection.": 1,
            "0 critical defects found.": 0,
        }
        for note, expected in examples.items():
            with self.subTest(note=note):
                self.assertEqual(parse_count(note).count, expected)

    def test_explicit_absence_and_ambiguous_notes(self):
        self.assertEqual(parse_count("No critical failures recorded.").count, 0)
        self.assertEqual(parse_count("None").count, 0)
        self.assertIsNone(parse_count("Some defects were observed.").count)


class ClassificationTests(unittest.TestCase):
    def test_thresholds_are_strict_and_overall_rule_is_independent(self):
        exact_boundary = ExtractionResult(
            CountEstimate(2, 1.0, ""),
            CountEstimate(5, 1.0, ""),
        )
        self.assertEqual(classify_defects(200, exact_boundary).status, "ok")

        minor_exact_boundary = ExtractionResult(
            CountEstimate(0, 1.0, ""),
            CountEstimate(6, 1.0, ""),
        )
        self.assertEqual(classify_defects(200, minor_exact_boundary).status, "ok")

        overall_only = ExtractionResult(
            CountEstimate(8, 1.0, ""),
            CountEstimate(28, 1.0, ""),
        )
        decision = classify_defects(1000, overall_only)
        self.assertEqual(decision.status, "alert")
        self.assertEqual(len(decision.reasons), 1)
        self.assertIn("Overall defects", decision.reasons[0])

    def test_uncertain_extraction_requires_manual_review(self):
        result = ExtractionResult(
            CountEstimate(None, 0.0, "unclear"),
            CountEstimate(2, 0.9, ""),
        )
        self.assertEqual(classify_defects(100, result).status, "manual_review")

    def test_confidence_equal_to_cutoff_is_accepted(self):
        result = ExtractionResult(
            CountEstimate(0, 0.5, "at the configured cutoff"),
            CountEstimate(2, 0.9, ""),
        )
        self.assertEqual(classify_defects(100, result).status, "ok")


class SamplePipelineTests(unittest.TestCase):
    def test_all_sample_reports_are_extracted_and_benchmarked(self):
        root = Path(__file__).resolve().parents[1]
        golden = json.loads((root / "data" / "golden_labels.json").read_text())
        with patch("qima_quality.pipeline.send_email"):
            result = run_pipeline(
                root / "data" / "inspection_reports",
                LocalMockExtractor(),
                "test@example.com",
                golden["labels"],
            )
        self.assertEqual(result["metrics"]["reports_found"], 12)
        self.assertEqual(result["metrics"]["reports_with_errors"], 0)
        self.assertEqual(
            result["metrics"]["benchmark"]["extraction_exact_match_accuracy"], 1.0
        )
        self.assertEqual(
            result["metrics"]["benchmark"]["classification_accuracy"], 1.0
        )
        alerts = [
            report["report_id"]
            for report in result["reports"]
            if report["decision"]["status"] == "alert"
        ]
        self.assertEqual(alerts, ["NA-CHI-021"])


if __name__ == "__main__":
    unittest.main()
