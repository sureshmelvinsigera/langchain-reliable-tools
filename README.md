# Designing Reliable Tools for LangChain Agents: Lessons From a Python Implementation

*How deterministic alias resolution, input validation, and test-driven development make AI-agent tools more dependable.*

#### Learning Objectives

- Explain why a tool should not trust the arguments a model supplies, even when the model selects the right tool.
- Resolve approved aliases to canonical identifiers deterministically in application code.
- Distinguish malformed input (a validation error) from an unknown business value (a safe not-found response).
- Use test-driven development with pytest parameterization to expose a failure before fixing it.
- State what local function tests do and do not prove about agent behavior.

#### Introduction

When an agent misbehaves, the first suspect is usually the prompt. We rewrite the instructions, try a different model, add an example or two. Sometimes that helps. Often the model was never the problem.

A model can pick exactly the right tool and still hand it an argument the tool cannot use. We ran into this while extending a fictional IT support agent built with Python and LangChain. A lookup that worked for "Password Reset" quietly failed for "forgot password", and the failure looked like a model mistake until we read the tool's code.

#### The right intent with the wrong argument

Picture an employee asking how to recover a forgotten password. Our agent has one relevant tool, `get_company_policy`, which returns approved IT policies from a catalog keyed by canonical identifiers.

```python
POLICIES = {
    "password_reset": (
        "Use the corporate self-service password reset portal. "
        "Never share passwords or MFA codes."
    ),
    "vpn": (
        "Open an IT ticket if the VPN fails after "
        "restarting the client and checking connectivity."
    ),
}
```

The model has no way to know that the catalog says `password_reset`. It sees a tool description and a user question, and it may well call the tool with `topic="forgot password"`. That is a perfectly reasonable argument.

Our first implementation handled capitalization and spacing, and nothing else.

```python
key = topic.strip().lower().replace(" ", "_")
```

This turns "Password Reset" into `password_reset`, which is a hit. It turns "forgot password" into `forgot_password`, which is not a key anywhere. The policy exists, the model asked for it sensibly, and the tool still answered that it found nothing.

The fault sat in an assumption: the tool expected the model to produce our internal vocabulary. Prompting the model to always emit `password_reset` would reduce the problem without removing it, so we looked for a fix the application could guarantee on its own.

#### Letting the application own the vocabulary

Approved synonyms belong in code, in a plain mapping from the phrases people use to the identifiers the catalog uses.

```python
POLICY_ALIASES = {
    "forgot password": "password_reset",
    "reset my password": "password_reset",
    "vpn access": "vpn",
}
```

The lookup consults that mapping first and falls back to the original normalization when no alias matches.

```python
normalized = topic.strip().lower()

key = POLICY_ALIASES.get(
    normalized,
    normalized.replace(" ", "_")
)
```

Notice what this does to the division of labor. The model still interprets the user's question and decides which tool to call. The application decides what a given string means and which policy text may be returned. Given the same input and an unchanged mapping, the same key comes out every time.

We were deliberate about what stayed out of the mapping. An alias like "access problem" could mean a VPN failure, a locked account, or a missing permission, and quietly picking one would turn ambiguity into false certainty. A tool that cannot tell should say so and send the person to the service desk.

Aliases only help when there is a string to resolve. The next failure came from a test that passed the tool nothing at all.

#### Two kinds of bad input

What should `lookup_policy(None)` do? Our original code called `.strip()` on its argument before checking anything, so `None` raised an `AttributeError` about `NoneType` having no attribute `strip`. Nothing in the function described what a valid call looked like, and the error message was an accident of implementation.

Two situations were being blurred together. An unknown topic, such as a policy that does not exist, is a legitimate business outcome with a safe answer. A malformed argument, such as `None`, a number, or an empty string, is a broken call that deserves a clear error.

```python
if not isinstance(topic, str) or not topic.strip():
    raise ValueError("Policy topic must be a non-empty string")
```

The function now rejects `None`, numeric values, empty strings, and whitespace-only strings with a `ValueError`. A well-formed topic that matches no policy still returns the message telling the employee to refer the question to the IT service desk.

That separation pays off later, in debugging, monitoring, and any recovery logic around the agent. A `ValueError` is the contract of this Python function. How the LangChain runtime surfaces it to the model is a separate question that we have not yet verified.

Both fixes started life as failing tests, and the order mattered more than we expected.

#### Writing the failing test first

We wrote the alias test before the alias existed. It compares what the canonical identifier returns with what the natural phrase returns.

```python
def test_password_alias():
    expected = lookup_policy("password_reset")
    actual = lookup_policy("forgot password")

    assert actual == expected
```

It failed for the right reason: one call returned the approved policy and the other returned the not-found message. Only then did we add the mapping and watch the test pass. Invalid-input tests came next, including the `None` case that failed on the first run, and a refactor of the normalization followed once those were green.

Related cases collapse neatly into a parameterized test, which also makes the intended behavior easy to read at a glance.

```python
import pytest

@pytest.mark.parametrize(
    "alias, canonical",
    [
        ("forgot password", "password_reset"),
        ("reset my password", "password_reset"),
        ("vpn access", "vpn"),
        (" VPN ACCESS ", "vpn"),
    ],
)
def test_policy_aliases(alias, canonical):
    assert lookup_policy(alias) == lookup_policy(canonical)
```

The padded, upper-case last case is worth a second look. It confirms that alias lookup happens after normalization, so users do not need to match our spacing or capitalization.

Our verified result is narrow and specific. Twelve pytest cases pass after the alias resolution and input validation changes, and they still pass on a fresh virtual environment built from `requirements.txt`. They cover canonical identifiers, formatting variations, approved aliases, unknown policies, and malformed values.

Twelve green tests still leave most of the interesting questions open.

#### What twelve passing tests leave open

These tests show that a deterministic Python function behaves as designed for the cases we wrote down. They say nothing about whether a model always selects the right tool, or supplies sensible arguments, or whether LangChain's agent runtime recovers cleanly from every tool exception. They also do not make the system production-ready.

Those claims need different evidence: tests at the tool boundary, agent runs with a scripted model, and live-model evaluations. The next step on our list is to call the LangChain `@tool` wrapper directly and watch how a validation error travels through the agent.

Everything in this article lives in the repository you are reading: `policy.py` holds the catalog, aliases and validation, `agent.py` wraps the lookup in a LangChain `@tool` and builds the agent with `create_agent`, and `tests/test_policy.py` contains the twelve cases. Python 3.11 or newer is enough to run the tests, and no API key is involved.

```bash
git clone https://github.com/sureshmelvinsigera/langchain-reliable-tools.git
cd langchain-reliable-tools

python3 -m venv .venv
source .venv/bin/activate   # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -v
```

The live agent is a separate step. Copy `.env.example` to `.env`, set `OPENAI_API_KEY` to your own key, and run `python agent.py`. That call goes to OpenAI and may incur charges, and `.env` is already ignored by git. How the agent runtime handles the tool's `ValueError` has not been verified yet, and dependency versions are range-pinned, not locked.

#### Summary

The model, the framework, and the application carry different responsibilities. The model reads language and proposes an action. LangChain coordinates the tool call. The application decides which inputs are valid and which policy text is allowed to leave the building.

Our fixes were small: an explicit alias mapping, a clear validation rule, and a test written before each change. What they bought us was a boundary we can reason about. When "forgot password" fails now, we know the cause is in code we can read, not in a prompt we can only hope the model follows.

The principle we are taking forward is simple. If the application can enforce something deterministically, it should not depend on a language model to guarantee it. That holds well beyond IT support, in retrieval systems, customer-support workflows, and any application that lets a model call tools.

This article describes a fictional learning implementation and locally verified function tests. Agent-level error handling, live-model evaluations, and production deployment remain future work.
