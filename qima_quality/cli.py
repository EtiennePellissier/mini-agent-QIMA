from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .pipeline import LocalMockExtractor, OpenAICompatibleExtractor, run_pipeline


ROOT = Path(__file__).resolve().parent.parent


def _load_golden(path: Path | None) -> dict[str, dict[str, int]] | None:
    if path is None:
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    labels = data.get("labels")
    if not isinstance(labels, dict):
        raise ValueError("The golden-label file must contain an object named 'labels'.")
    return labels


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract defect counts, evaluate thresholds, and notify stakeholders."
    )
    parser.add_argument(
        "--reports", type=Path, default=ROOT / "data" / "inspection_reports"
    )
    parser.add_argument(
        "--provider",
        choices=("mock", "openai"),
        default="mock",
        help="mock runs locally; openai makes API calls only when explicitly selected",
    )
    parser.add_argument(
        "--golden",
        type=Path,
        default=ROOT / "data" / "golden_labels.json",
        help="optional labeled benchmark used to measure extraction/classification accuracy",
    )
    parser.add_argument(
        "--stakeholder",
        default=os.getenv("QIMA_STAKEHOLDER_EMAIL", "quality-team@example.com"),
    )
    args = parser.parse_args(argv)

    try:
        if args.provider == "openai":
            extractor = OpenAICompatibleExtractor(
                api_key=os.getenv("OPENAI_API_KEY", ""),
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                endpoint=os.getenv(
                    "OPENAI_BASE_URL",
                    "https://api.openai.com/v1/chat/completions",
                ),
            )
        else:
            extractor = LocalMockExtractor()
        labels = _load_golden(args.golden) if args.golden and args.golden.exists() else None
        result = run_pipeline(args.reports, extractor, args.stakeholder, labels)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["errors"] else 0
