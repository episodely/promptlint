"""Lint LLM prompts for common problems."""
import re, sys, argparse, json

VAGUE = ["somehow", "etc", "and so on", "stuff", "things", "good", "nice", "better", "as needed", "appropriate", "some kind of", "maybe"]
FORMAT_HINTS = ["json", "markdown", "bullet", "table", "csv", "yaml", "xml", "format", "sentences", "words", "steps", "list"]
ABSOLUTES = [("always", "never"), ("must", "must not"), ("only", "also")]

def lint(prompt: str):
    issues = []
    low = prompt.lower()
    words = re.findall(r"[\w']+", low)
    if len(words) < 8:
        issues.append(("warn", "too-short", "Prompt is very short; add context, audience and goal."))
    for v in VAGUE:
        if re.search(rf"\b{re.escape(v)}\b", low):
            issues.append(("info", "vague-word", f"Vague wording: '{v}'. Say what you actually want."))
    if not any(h in low for h in FORMAT_HINTS):
        issues.append(("warn", "no-output-format", "No output format stated (JSON, bullets, length...)."))
    if not re.search(r"\b(you are|act as|as a|role)\b", low):
        issues.append(("info", "no-role", "No role or audience given."))
    for a, b in ABSOLUTES:
        if re.search(rf"\b{a}\b", low) and re.search(rf"\b{b}\b", low):
            issues.append(("warn", "possible-conflict", f"Uses both '{a}' and '{b}'. Check the rules do not contradict."))
    if "{{" in prompt or "{%" in prompt:
        if re.search(r"\{\{\s*\}\}", prompt):
            issues.append(("error", "empty-placeholder", "Empty template placeholder {{ }}."))
    if re.search(r"ignore (all )?(previous|prior) instructions", low):
        issues.append(("warn", "injection-pattern", "Contains a prompt-injection style phrase."))
    sentences = [s for s in re.split(r"[.!?\n]+", prompt) if s.strip()]
    long = [s for s in sentences if len(s.split()) > 60]
    if long:
        issues.append(("info", "long-sentence", f"{len(long)} sentence(s) over 60 words; split them."))
    if not prompt.strip().endswith(("?", ".", "```", ":", "}")) and len(words) >= 8:
        issues.append(("info", "no-ending", "Prompt ends abruptly; end with the explicit task."))
    return issues

def main(argv=None):
    p = argparse.ArgumentParser(prog="promptlint")
    p.add_argument("file", nargs="?")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    text = open(a.file, encoding="utf-8").read() if a.file else sys.stdin.read()
    issues = lint(text)
    if a.json:
        print(json.dumps([dict(level=l, code=c, message=m) for l, c, m in issues], indent=2))
    else:
        for l, c, m in issues:
            print(f"[{l}] {c}: {m}")
        if not issues:
            print("No issues found.")
    return 1 if any(l == "error" for l, _, _ in issues) else 0

if __name__ == "__main__":
    sys.exit(main())
