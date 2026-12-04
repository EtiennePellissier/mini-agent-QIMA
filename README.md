# Quality Inspection Pipeline

Reads inspection reports in JSON format, extracts defect counts from audit notes, checks them against quality thresholds, and prints an alert when needed.

## Run offline

```bash
python -m qima_quality --provider mock
```

The `mock` provider uses a local parser for offline runs. The default provider uses an LLM.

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

Only the two audit notes are sent to the provider. API use may incur charges. Keep your key out of source files and Git. Emails are printed to the terminal; none are sent.

## Tests

Run the offline test suite with:

```bash
python -m unittest discover -s tests -v
```

The API adapter tests use mocked responses and need no key or network access. An optional live test sends synthetic notes and may incur charges:

```bash
export OPENAI_API_KEY="your-api-key"
export RUN_LLM_INTEGRATION_TESTS=1
python -m unittest discover -s tests -p "test_llm_integration.py" -v
```

## Project files

- `qima_quality/pipeline.py` contains extraction, validation, threshold checks, and metrics.
- `qima_quality/cli.py` handles command-line options and configuration.
- `data/inspection_reports/` contains the sample reports.
- `data/golden_labels.json` contains reference counts for the 12 sample reports.
- `tests/` contains offline tests and the optional live LLM test.
