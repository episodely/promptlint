# promptlint

A tiny linter for LLM prompts. Catches the mistakes that make answers vague: no output format, vague wording, no role, contradicting rules, abrupt endings, empty template placeholders and injection-style phrases. Pure Python, no dependencies.

```
$ echo "write some stuff about cities" | python -m promptlint
[warn] too-short: Prompt is very short; add context, audience and goal.
[info] vague-word: Vague wording: 'stuff'. Say what you actually want.
[warn] no-output-format: No output format stated (JSON, bullets, length...).
[info] no-role: No role or audience given.
```

## Install

```
pip install episodely-promptlint
```

Or copy `promptlint.py` into your project, it has no dependencies.

## Usage

```
python -m promptlint prompt.txt
python -m promptlint prompt.txt --json     # for CI
```

Exit code is 1 only for `error` level issues, so you can gate CI on it. Bad input fails cleanly: a missing file, a directory or a non-UTF-8 file prints one line to stderr and exits 2, never a traceback. Files saved with a UTF-8 BOM are fine.

```python
from promptlint import lint
lint(open("prompt.txt").read())  # [(level, code, message), ...]
```

## Rules

too-short, vague-word, no-output-format, no-role, possible-conflict, empty-placeholder, injection-pattern, long-sentence, no-ending. Rules are plain functions in `promptlint.py`; add your own.

## Test

```
python -m pytest
```

MIT licensed.
