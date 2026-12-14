# LangChain Reliable Tools

[![tests](https://github.com/sureshmelvinsigera/langchain-reliable-tools/actions/workflows/tests.yml/badge.svg)](https://github.com/sureshmelvinsigera/langchain-reliable-tools/actions/workflows/tests.yml)

A small, test-driven example of making a LangChain agent tool dependable. A fictional IT-support agent calls a `get_company_policy` tool, and the application, not the model, decides what each argument means and which policy text may be returned.

The model can choose the right tool and still pass an argument the tool cannot use, such as `"forgot password"` when the catalog key is `password_reset`. This repo shows how three plain Python techniques close that gap:

- Deterministic alias resolution from approved phrases to canonical policy keys.
- Input validation that separates malformed arguments (a `ValueError`) from unknown but valid topics (a safe not-found message).
- Test-driven development with pytest parameterization.

## Project layout

```text
.
├── policy.py            # policies, approved aliases, lookup_policy() with validation
├── agent.py             # LangChain @tool wrapper and create_agent entry point
├── tests/
│   └── test_policy.py   # 12 pytest cases for lookup_policy()
├── pytest.ini
├── requirements.txt
└── .env.example         # configuration template (placeholders only)
```

## How it works

`lookup_policy()` in `policy.py` does three things in order:

1. Rejects anything that is not a non-empty string by raising `ValueError("Policy topic must be a non-empty string")`.
2. Normalizes the topic (trim and lower-case), then looks it up in `POLICY_ALIASES`. If there is no alias, it falls back to replacing spaces with underscores.
3. Returns the matching policy, or `Policy not found. Refer the question to the IT service desk.` when nothing matches.

Aliases are deliberately narrow. Ambiguous phrases such as "access problem" are not mapped, because a tool should not turn ambiguity into false certainty.

## Setup

Requires Python 3.11 or newer.

```bash
git clone https://github.com/sureshmelvinsigera/langchain-reliable-tools.git
cd langchain-reliable-tools

python3 -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run the tests

The policy tests are deterministic and need no API key.

```bash
python -m pytest -v
```

## Run the agent (optional)

The live agent calls OpenAI, which may incur charges.

```bash
cp .env.example .env
# edit .env and set OPENAI_API_KEY to your own key
python agent.py
```

Never commit `.env` or credentials. `.env` is already in `.gitignore`.

## What has been verified

- On a fresh virtual environment (Python 3.13, `langchain` 1.6.0, `langchain-openai` 1.8.10, `pytest` 9.2.0), all 12 tests in `tests/test_policy.py` pass with both `python -m pytest` and `pytest`.
- A GitHub Actions workflow runs the same tests on Python 3.11 and 3.12 for each push and pull request.

## What has not been verified

- How the LangChain runtime surfaces the tool's `ValueError` to the model, and whether the agent recovers from it.
- That a language model always selects this tool or supplies sensible arguments. That needs agent-level tests and live-model evaluations.
- Dependency versions are specified as ranges, not locked.

The code is an educational example with fictional data, not a production service.

## License

MIT. See [LICENSE](LICENSE).
