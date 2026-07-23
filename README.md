# AI Code Reviewer

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)]()
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)]()
[![Pydantic](https://img.shields.io/badge/Validation-Pydantic%20v2-E92063?logo=pydantic&logoColor=white)]()
[![Ruff](https://img.shields.io/badge/Lint-Ruff-D7FF64?logo=ruff&logoColor=black)]()
[![Mypy](https://img.shields.io/badge/Types-Mypy-2A6DB2)]()
[![Pytest](https://img.shields.io/badge/Tests-Pytest-0A9EDC?logo=pytest&logoColor=white)]()

An LLM-powered code review tool for Python. Submit a file, a whole project
(zip or public GitHub repository), or a before/after diff, and receive a
structured review: line-anchored comments with category and severity, plus a
deterministic **Approve / Request Changes / Comment** verdict.

The core design principle: **the model advises, the pipeline decides.** Model
output is treated as untrusted input — validated, repaired, filtered, and
overridden by fixed rules before anything reaches the screen.

---

## Table of Contents

- [Key Features](#key-features)
- [Architecture](#architecture)
- [Working Mechanism](#working-mechanism)
- [Tools & Technologies](#tools--technologies)
- [Getting Started](#getting-started)
- [Usage](#usage)
- [Configuration](#configuration)
- [Project Structure](#project-structure)
- [Testing & Evaluation](#testing--evaluation)
- [Limitations](#limitations)

---

## Key Features

| Feature | Description |
| --- | --- |
| **Multiple input modes** | Paste code, upload a `.py` file, upload a project `.zip`, review a public GitHub repository, or review a unified diff |
| **Structured reviews** | Every comment carries a line number, category (Bug, Security, Style/Convention, Performance, Best Practice) and severity (Blocking, Suggestion, Nitpick) |
| **Deterministic verdicts** | Final verdict computed by fixed rules, never left to the model |
| **Static analysis grounding** | ruff and bandit findings are fed into the prompt so the model comments on verifiable problems |
| **Provider-agnostic** | Works with Hugging Face Inference, Groq, OpenRouter, or Ollama through one environment variable |
| **Result caching** | Identical submissions are served from an in-memory LRU cache at zero API cost |
| **Review history** | Every review is stored in SQLite; resubmitted code or unchanged repositories trigger an “already reviewed” notice |
| **CLI + CI gate** | `ai-review` command exits non-zero on failing verdicts, usable as a merge gate |
| **Streaming UX** | Model tokens stream into the UI in real time |

---

## Architecture

The application is layered so that business logic never depends on the UI:
Streamlit lives only in `app/main.py` and `app/ui/`, the LLM API is isolated
in `app/core/llm_client.py`, and each pipeline stage is a single-purpose
module under `app/services/`.

### Review pipeline

```
┌────────────────────────────────────────────────────────────┐
│                       INPUT SOURCES                        │
│    pasted code · .py upload · .zip · GitHub URL · diff     │
└──────────────────────────────┬─────────────────────────────┘
                               ▼
┌────────────────────────────────────────────────────────────┐
│ 1  VALIDATION       size limits · UTF-8 · ast.parse ·      │
│                     line-safe truncation                   │
├────────────────────────────────────────────────────────────┤
│ 2  CACHE LOOKUP     sha256(code + model + settings)        │  ── hit ─► instant result
├────────────────────────────────────────────────────────────┤
│ 3  STATIC ANALYSIS  ruff · bandit pre-pass (grounding)     │
├────────────────────────────────────────────────────────────┤
│ 4  PROMPT ASSEMBLY  line numbers · few-shot example ·      │
│                     static findings · strict JSON contract │
└──────────────────────────────┬─────────────────────────────┘
                               ▼
┌────────────────────────────────────────────────────────────┐
│ 5  LLM CALL         OpenAI-compatible chat completion      │
│                     retries + backoff + jitter · streaming │
│                     HF Inference / Groq / OpenRouter /     │
│                     Ollama — selected via LLM_BASE_URL     │
└──────────────────────────────┬─────────────────────────────┘
                               ▼
┌────────────────────────────────────────────────────────────┐
│ 6  PARSE & REPAIR   extract JSON → pydantic validation →   │
│                     local repair → LLM self-repair (last)  │
├────────────────────────────────────────────────────────────┤
│ 7  POST-PROCESS     drop invalid line refs · dedupe by     │
│                     (line, category), keep max severity    │
├────────────────────────────────────────────────────────────┤
│ 8  VERDICT          deterministic rules — policy as code   │
├────────────────────────────────────────────────────────────┤
│ 9  PERSIST          LRU cache · SQLite history ·           │
│                      duplicate detection (hash / SHA)      │
└──────────────────────────────┬─────────────────────────────┘
                               ▼
                Streamlit UI  ·  ai-review CLI (CI gate)
```

Project reviews (zip / GitHub) execute stages 1–8 once per file, then
aggregate the per-file results into an overall project verdict.

---

## Working Mechanism

| Stage | Module | What happens |
| --- | --- | --- |
| 1. Validation | `services/code_input.py` | Size limits, UTF-8 decoding, `ast.parse` syntax check (warning, not rejection). Oversized code is truncated **on a line boundary** so line numbers stay accurate |
| 2. Cache lookup | `services/cache.py` | Key = sha256 of code + model + settings. A hit returns the stored result instantly |
| 3. Static analysis | `services/static_analysis.py` | ruff and bandit run on a temp copy; findings are normalized and reused in stage 4 |
| 4. Prompt assembly | `prompts/templates.py` | Code is line-numbered (`12 | def ...`); one few-shot example (SQL injection) fixes the output shape; static findings are appended as grounding; strict JSON is demanded |
| 5. LLM call | `core/llm_client.py` | Single OpenAI-compatible chat completion. 429/5xx retried with exponential backoff + jitter; 401/403 fail fast; tokens stream to the UI |
| 6. Parse & repair | `services/reviewer.py` | JSON extracted from surrounding prose → Pydantic validation → local repair (trailing commas, smart quotes, missing braces) → one LLM self-repair call as last resort |
| 7. Post-processing | `services/reviewer.py` | Comments pointing at nonexistent lines are dropped; duplicates on the same (line, category) merge, keeping the highest severity; all removals are counted and reported |
| 8. Verdict | `services/verdict.py` | Deterministic policy (below). Model disagreement is flagged as an override |
| 9. Persistence | `services/history.py` | Result recorded in SQLite with hash, verdict, counts, and — for repositories — the commit SHA |

### Verdict policy

| Condition | Verdict |
| --- | --- |
| Any **Blocking** comment | Request Changes |
| Any **Suggestion**, or more than 2 comments total | Comment |
| Otherwise | Approve |

### Duplicate detection

- **Code / zip:** a sha256 fingerprint of the input is checked against history;
  a match shows the previous verdict and date instead of silently re-reviewing.
- **GitHub repository:** the latest commit SHA is fetched and compared with the
  SHA stored at the last review — “no new commits since your last review”
  short-circuits an unnecessary run.

---

## Tools & Technologies

### Runtime

| Tool | Purpose |
| --- | --- |
| **Python 3.11+** | Language |
| **Streamlit** | Web UI (tabs, sliders, streaming output) |
| **Pydantic v2** | Schema validation of every model response |
| **pydantic-settings + python-dotenv** | Typed configuration from `.env` |
| **huggingface_hub** | Client for the default inference provider |

### Standard library (zero extra dependencies)

| Module | Used for |
| --- | --- |
| `sqlite3` | Review history and duplicate detection |
| `hashlib` | Cache keys and input fingerprints |
| `difflib` | Local diff computation for the diff review mode |
| `ast` | Syntax checking of submitted code |
| `zipfile` / `urllib` | Project zip extraction and GitHub downloads |

### Development & quality

| Tool | Purpose |
| --- | --- |
| **uv** | Dependency management and reproducible environments |
| **pytest** | ~120 offline tests (LLM fully mocked) |
| **ruff** | Linting and import sorting — also used at runtime as the pre-pass |
| **bandit** | Security linting in the runtime pre-pass |
| **mypy** | Static type checking |
| **GitHub Actions** | CI on Python 3.11 and 3.12 |

### Model

| | |
| --- | --- |
| Default model | `openai/gpt-oss-120b` (open-weights, hosted inference) |
| Temperature | `0.1` — reviews should be repeatable |
| Providers | Hugging Face Inference (default), Groq, OpenRouter, Ollama Cloud, local Ollama |

---

## Getting Started

### Prerequisites

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/) installed
- An API key for at least one supported provider

### Installation

```bash
# 1. Clone and enter the project
git clone <repository-url>
cd ai-code-reviewer

# 2. Install dependencies (creates .venv automatically)
uv sync --dev

# 3. Configure credentials
cp .env.example .env
#    edit .env and set HF_API_TOKEN (and LLM_BASE_URL if not using HF)
```

### Run the web app

```bash
uv run streamlit run app/main.py
```

Open `localhost:8501`. Four tabs are available:

| Tab | Purpose |
| --- | --- |
| **Review code** | Paste a snippet or upload a single `.py` file |
| **Review project** | Upload a `.zip` or paste a public GitHub URL |
| **Review diff** | Paste before/after versions; the diff is computed locally |
| **History** | Past reviews with verdicts, counts, and summary stats |

### Run the CLI

```bash
uv run ai-review path/to/file.py
uv run ai-review path/to/file.py --fail-on request-changes  # non-zero exit code
```

The `--fail-on` flag makes the command exit non-zero when the review meets the
threshold, so it can gate a CI pipeline or a pre-commit hook.

---

## Configuration

All settings are read from `.env` (see `.env.example` for the full list):

| Variable | Default | Description |
| --- | --- | --- |
| `HF_API_TOKEN` | — | API key for the active provider |
| `HF_MODEL_REPO_ID` | `openai/gpt-oss-120b` | Model identifier |
| `LLM_BASE_URL` | *(empty)* | Empty → Hugging Face Inference; set → any OpenAI-compatible endpoint |
| `DEFAULT_TEMPERATURE` | `0.1` | Sampling temperature |
| `DEFAULT_MAX_TOKENS` | `2048` | Response token budget |
| `ENABLE_CACHE` | `true` | In-memory result cache |
| `ENABLE_STATIC_ANALYSIS` | `true` | ruff / bandit pre-pass |
| `ENABLE_HISTORY` | `true` | SQLite history + duplicate detection |
| `MAX_ZIP_FILES` | `25` | Max files reviewed per project |
| `REQUEST_TIMEOUT_S` | `180` | Per-request timeout |

### Switching providers

Set `LLM_BASE_URL` and put that provider's API key in `HF_API_TOKEN`.
No code changes are required.

| Provider | `LLM_BASE_URL` | Model name format |
| --- | --- | --- |
| Groq | `https://api.groq.com/openai/v1` | `openai/gpt-oss-120b` |
| OpenRouter | `https://openrouter.ai/api/v1` | `openai/gpt-oss-120b` |
| Ollama Cloud | `https://ollama.com/v1` | `gpt-oss:120b` |
| Ollama (local) | `http://localhost:11434/v1` | `gpt-oss:120b` |

---

## Project Structure

```
ai-code-reviewer/
├── app/
│   ├── main.py              # Streamlit UI — the only file importing streamlit
│   ├── cli.py               # ai-review command (CI gate)
│   ├── config.py            # Typed settings loaded from .env
│   ├── core/
│   │   ├── llm_client.py    # The only file that talks to the LLM API
│   │   └── errors.py        # Typed error hierarchy
│   ├── prompts/             # System prompt + message templates
│   ├── schemas/             # Pydantic models: comments, reviews, verdicts
│   ├── services/            # Pipeline stages (one job per file)
│   └── ui/                  # Rendering helpers (badges, comment cards)
├── tests/                   # Offline test suite (LLM mocked)
├── eval/                    # Labeled dataset + scoring harness
├── data/samples/            # Demo inputs
├── .github/workflows/ci.yml # ruff + mypy + pytest on 3.11 / 3.12
└── pyproject.toml
```

---

## Testing & Evaluation

Correctness and review quality are measured separately.

**Tests** verify the pipeline mechanics — parsing, repair, dedup, verdict
rules, caching, history, zip/GitHub input — with the LLM mocked, so the whole
suite runs offline in seconds:

```bash
uv run pytest        # ~120 tests, no network required
uv run ruff check .
uv run mypy
```

**Evaluation** measures how good the reviews actually are. A labeled dataset
of 15 samples (bugs, security issues, performance problems, style issues, and
clean files that must be approved) is scored for per-category precision,
recall and F1, plus verdict accuracy:

```bash
uv run python eval/run_eval.py   # writes a Markdown report to eval/results/
```

Prompt changes are validated against these scores rather than by inspection.

---

## Limitations

- **Python only.** Other languages would need their own prompt templates and
  static-analysis wiring.
- **The model can still be wrong.** It may miss real defects or flag harmless
  code; the evaluation harness exists to quantify this rather than guess.
- **Public repositories only** for the GitHub input mode (default branch).
- **Static analysis is best-effort.** Missing ruff/bandit binaries are skipped
  silently rather than failing the review.
