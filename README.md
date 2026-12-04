# Quality Inspection Pipeline

This project reads inspection reports in JSON format, extracts defect counts from audit notes, checks the counts against quality thresholds, and prints a simulated email alert when needed.

## Requirements

- Python 3.10 or later
- No third-party packages are needed

## Run offline

```bash
python -m qima_quality --provider mock
```

The `mock` provider uses a small local parser. It is useful for offline runs, but it does not understand varied wording as well as an LLM.

## Run with an LLM

The default provider uses an OpenAI-compatible Chat Completions API. Set your API key before running:

```bash
export OPENAI_API_KEY="your-api-key"
python -m qima_quality
```

By default, the model is `gpt-4o-mini` and the endpoint is OpenAI's Chat Completions endpoint. To use another compatible service, set its model and endpoint:

```bash
export OPENAI_MODEL="your-model"
export OPENAI_BASE_URL="https://your-provider.example/v1/chat/completions"
```

Only the two audit notes are sent to the provider. API use may incur charges. Keep your key out of source files and Git. The project does not send real emails; it prints a simulated email to the terminal.

## Quality rules

The pipeline raises an alert when any defect rate is above its threshold:

| Rate | Threshold |
| --- | ---: |
| Major defects | 1% |
| Minor defects | 3% |
| All defects combined | 3.5% |

The comparison is strict: a rate equal to a threshold does not raise an alert. If a count is unclear or its confidence is below `0.5`, the report is marked for manual review.

## Tests

Run the offline test suite with:

```bash
python -m unittest discover -s tests -v
```

The tests for the API adapter use mocked responses and do not need a key or make network requests. There is also an optional live test using synthetic notes. It may incur charges:

```bash
export OPENAI_API_KEY="your-api-key"
export RUN_LLM_INTEGRATION_TESTS=1
python -m unittest discover -s tests -p "test_llm_integration.py" -v
```

## Project files

- `qima_quality/pipeline.py` contains extraction, validation, threshold checks, and metrics.
- `qima_quality/cli.py` handles command-line options and configuration.
- `data/inspection_reports/` contains the sample reports.
- `data/golden_labels.json` contains labels for the sample benchmark.
- `tests/` contains offline tests and the optional live LLM test.

The benchmark covers only the supplied sample reports. Its scores do not predict performance on new reports. Review the extraction results before using them for real quality decisions.
