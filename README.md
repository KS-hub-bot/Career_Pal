# CareerPal: Conversational Job Preference Agent with Tool Use and Memory

A chat agent that **learns what a person wants from a conversation** and turns it into validated, structured JSON
(roles, skills, locations, work mode, salary, and things they would **never** take). It then searches jobs using that memory.

**Stack:** Python 3.10+, any OpenAI-compatible LLM API (function calling), Pydantic, FastAPI.

## How it works

```
user message ─► input guard (blocks injection/oversize) ─► LLM (system prompt + saved preferences + last 12 messages)
                                                              │  tool calls?
                         ┌────────────────────────────────────┤
                         ▼                                     ▼
          update_preferences / add_deal_breaker          search_jobs (filters out deal-breakers)
          (Pydantic-validated, saved to disk)                  │
                         └──────────── tool results ───────────┘──► loop until the LLM answers in text
```

| Component | File | Details |
|---|---|---|
| Structured output | `careerpal/schema.py` | `Preferences` Pydantic model validates and normalises everything the agent saves |
| Tool use / function calling | `careerpal/tools.py`, `agent.py` | JSON-schema tool definitions; the model requests a tool call, the app runs it and returns the result |
| Memory | `careerpal/memory.py` | Short-term = recent messages; long-term = `Preferences` saved to JSON. Deal-breakers persist across turns and sessions |
| Few-shot prompting | `careerpal/prompts.py` | `v2` adds rules and worked examples; `v1` is a bare prompt kept as a baseline |
| Guardrails | `agent.py`, `tools.py` | Input guard (injection/length), grounding rules in the prompt, Pydantic tool validation, retries with backoff |
| Evaluation | `eval/run_eval.py` | 50 labelled chats, exact field checks **and** an LLM-as-judge, comparing prompt versions |

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env        # add a free Groq key (console.groq.com) as LLM_API_KEY

python -m careerpal.cli --user me          # chat in the terminal; type "prefs" to see saved JSON
uvicorn careerpal.api:app --reload         # or the API: http://127.0.0.1:8000/docs
```

Example: *"I want remote data scientist roles in Pune, but never fintech"* -> *"show me jobs"* -> quit, restart with the
same `--user me` and ask for jobs again. The deal-breaker is still remembered.

### API

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/chat` | `{"session_id": "abc", "message": "..."}` -> reply + current preferences |
| `GET` | `/preferences/{session_id}` | Saved preferences for a session |

## Evaluation

```bash
python eval/make_test_chats.py                      # regenerates data/test_chats.jsonl (45 normal + 5 injection)
python eval/run_eval.py --versions v1 v2 --limit 10 --sleep 1     # quick check, then drop --limit
```

Each chat gets two scores:

- **Field accuracy**: did the saved JSON contain the expected role, city, work mode and deal-breaker?
- **LLM judge**: 1-5 for preference accuracy, groundedness and helpfulness.

Results are written to `results/comparison.md` (summary table) and `results/eval_<version>.json` (per chat).
On free-tier APIs, use `--limit` and `--sleep` to stay within rate limits. Judge scores are noisy, which is why
the deterministic field checks are reported alongside them.

## Tests

```bash
pytest -q
```

No API key needed: the tests use a scripted fake LLM to cover the tool loop, validation errors, retries, injection
blocking, deal-breaker filtering and memory persistence.

## Project structure

```
careerpal/      agent loop, tools, memory, prompts, schema, CLI and FastAPI app
data/           jobs.json (300 synthetic listings) and test_chats.jsonl (evaluation set)
eval/           evaluation scripts (field checks + LLM-as-judge)
scripts/        make_jobs.py regenerates the synthetic job listings
tests/          offline unit tests
```

## Limitations and next steps

- Job search is keyword-based over 300 synthetic listings. It could be swapped for the semantic `/search` endpoint
  of the companion JobMatch AI project for real retrieval.
- API sessions are kept in memory, so they reset when the server restarts (saved preferences on disk persist).
- The injection filter is a simple regex; a production system would add a classifier-based check.
