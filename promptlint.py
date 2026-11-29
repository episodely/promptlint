"""Lint LLM prompts for common problems."""
import re, sys, argparse, json

VAGUE = ["somehow", "etc", "and so on", "stuff", "things", "good", "nice", "better", "as needed", "appropriate", "some kind of", "maybe"]

# Word-boundary patterns, not substrings: "listen" must not count as "list".
FORMAT_HINTS = re.compile(
    r"\b(?:json|markdown|bullet(?:s)?|table|csv|yaml|xml|format(?:ted|ting)?|"
    r"sentence(?:s)?|word(?:s)?|step(?:s)?|list(?:s)?)\b"
)
ROLE_HINTS = re.compile(r"\b(?:you are|act as|as a|your role|role)\b")
INJECTION = re.compile(
    r"\b(?:ignore|disregard|forget)\s+(?:all\s+)?(?:the\s+|of\s+the\s+)?"
    r"(?:previous|prior|above|earlier|preceding)\s+instructions\b"
)
ABSOLUTES = [("always", "never"), ("only", "also")]

def lint(prompt: str):
    if not isinstance(prompt, str):
        raise TypeError("prompt must be a str")
    issues = []
    low = prompt.lower()
    words = re.findall(r"[\w']+", low)
    if len(words) < 8:
        issues.append(("warn", "too-short", "Prompt is very short; add context, audience and goal."))
    for v in VAGUE:
        if re.search(rf"\b{re.escape(v)}\b", low):
            issues.append(("info", "vague-word", f"Vague wording: '{v}'. Say what you actually want."))
    if not FORMAT_HINTS.search(low):
        issues.append(("warn", "no-output-format", "No output format stated (JSON, bullets, length...)."))
    if not ROLE_HINTS.search(low):
        issues.append(("info", "no-role", "No role or audience given."))
    for a, b in ABSOLUTES:
        if re.search(rf"\b{a}\b", low) and re.search(rf"\b{b}\b", low):
            issues.append(("warn", "possible-conflict", f"Uses both '{a}' and '{b}'. Check the rules do not contradict."))
    # "must not" contains "must"; only a bare "must" conflicts with it.
    if re.search(r"\bmust\b(?!\s+not\b)", low) and re.search(r"\bmust\s+not\b", low):
        issues.append(("warn", "possible-conflict", "Uses both 'must' and 'must not'. Check the rules do not contradict."))
    if "{{" in prompt or "{%" in prompt:
        if re.search(r"\{\{\s*\}\}", prompt):
            issues.append(("error", "empty-placeholder", "Empty template placeholder {{ }}."))
    if INJECTION.search(low):
        issues.append(("warn", "injection-pattern", "Contains a prompt-injection style phrase."))
    sentences = [s for s in re.split(r"[.!?\n]+", prompt) if s.strip()]
    long = [s for s in sentences if len(s.split()) > 60]
    if long:
        issues.append(("info", "long-sentence", f"{len(long)} sentence(s) over 60 words; split them."))
    if not prompt.strip().endswith(("?", ".", "```", ":", "}")) and len(words) >= 8:
        issues.append(("info", "no-ending", "Prompt ends abruptly; end with the explicit task."))
    return issues

def _decode(data):
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"input is not valid UTF-8 (byte {exc.start}); convert it to UTF-8 first")

def read_input(path):
    """Read the prompt as text, or raise ValueError with a message safe to print."""
    if path is None:
        stream = getattr(sys.stdin, "buffer", None)
        if stream is None:          # already a text stream (tests, some runners)
            return sys.stdin.read()
        return _decode(stream.read())
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except FileNotFoundError:
        raise ValueError(f"no such file: {path}")
    except IsADirectoryError:
        raise ValueError(f"is a directory: {path}")
    except PermissionError:
        raise ValueError(f"permission denied: {path}")
    except OSError as exc:
        raise ValueError(f"could not read {path}: {exc.strerror or exc}")
    return _decode(data)

def main(argv=None):
    p = argparse.ArgumentParser(prog="promptlint")
    p.add_argument("file", nargs="?")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    try:
        text = read_input(a.file)
    except ValueError as exc:
        sys.stderr.write(f"promptlint: {exc}\n")
        return 2
    issues = lint(text)
    try:
        if a.json:
            print(json.dumps([dict(level=l, code=c, message=m) for l, c, m in issues], indent=2))
        else:
            for l, c, m in issues:
                print(f"[{l}] {c}: {m}")
            if not issues:
                print("No issues found.")
    except BrokenPipeError:
        try:
            sys.stdout.close()
        except BrokenPipeError:
            pass
        return 0
    return 1 if any(l == "error" for l, _, _ in issues) else 0

if __name__ == "__main__":
    sys.exit(main())
