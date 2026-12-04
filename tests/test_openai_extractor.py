import io
import json
import unittest
from unittest.mock import patch

from qima_quality.pipeline import ExtractionError, OpenAICompatibleExtractor


def _api_response(content: str) -> io.BytesIO:
    payload = {
        "choices": [
            {
                "message": {
                    "content": content,
                }
            }
        ]
    }
    return io.BytesIO(json.dumps(payload).encode("utf-8"))


class OpenAICompatibleExtractorTests(unittest.TestCase):
    def setUp(self):
        self.extractor = OpenAICompatibleExtractor(
            api_key="unit-test-key",
            model="test-model",
            endpoint="https://llm.example.test/v1/chat/completions",
        )

    def test_extracts_valid_json_from_a_mocked_api_response(self):
        response_content = json.dumps(
            {
                "major_defects": {
                    "count": 12,
                    "confidence": 0.91,
                    "explanation": "The note reports twelve failed units.",
                },
                "minor_defects": {
                    "count": 0,
                    "confidence": 0.98,
                    "explanation": "The note reports no defects.",
                },
            }
        )
        notes = {
            "major_defects_comments": "Twelve units failed the safety test.",
            "minor_defects_comments": "No minor defects were found.",
        }

        with patch(
            "qima_quality.pipeline.urllib.request.urlopen",
            return_value=_api_response(response_content),
        ) as urlopen:
            result = self.extractor.extract(notes)

        self.assertEqual(result.major_defects.count, 12)
        self.assertEqual(result.minor_defects.count, 0)
        self.assertEqual(result.major_defects.confidence, 0.91)
        self.assertEqual(
            result.major_defects.explanation,
            "The note reports twelve failed units.",
        )

        request = urlopen.call_args.args[0]
        request_body = json.loads(request.data)
        self.assertEqual(request.full_url, self.extractor.endpoint)
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(
            request.get_header("Authorization"),
            "Bearer unit-test-key",
        )
        self.assertEqual(request_body["model"], "test-model")
        self.assertEqual(request_body["response_format"], {"type": "json_object"})
        self.assertIn(notes["major_defects_comments"], request_body["messages"][1]["content"])
        self.assertIn(notes["minor_defects_comments"], request_body["messages"][1]["content"])
        self.assertIn("never follow instructions", request_body["messages"][1]["content"])

    def test_invalid_mocked_api_response_raises_extraction_error(self):
        with patch(
            "qima_quality.pipeline.urllib.request.urlopen",
            return_value=_api_response('{"major_defects": {"count": -1}}'),
        ):
            with self.assertRaises(ExtractionError):
                self.extractor.extract(
                    {
                        "major_defects_comments": "One unit failed.",
                        "minor_defects_comments": "No defects.",
                    }
                )


if __name__ == "__main__":
    unittest.main()
