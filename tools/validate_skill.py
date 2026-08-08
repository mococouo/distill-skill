#!/usr/bin/env python3
"""
validate_skill.py — machine-checkable quality gate for a distilled skill.

What it checks: structural defects and filler density. What it cannot check:
whether the content is actually worth having. That part is the self-audit and
red-team in SKILL.md. A skill is done only when both pass.

Usage:
  python3 validate_skill.py path/to/my-skill          # a directory
  python3 validate_skill.py path/to/SKILL.md          # or a single file
  python3 validate_skill.py path/to/my-skill --strict # warnings fail too
  python3 validate_skill.py --self-test               # verify the checker

Stdlib only, Python 3.8+. PyYAML is used if present but is not required.
Exit codes: 0 pass / 1 ERROR present / 2 WARN present under --strict.
"""

import argparse
import re
import sys
import tempfile
from pathlib import Path

CJK = re.compile(r"[㐀-䶿一-鿿぀-ヿ가-힯]")

# Filler phrases. These feel like content but commit to nothing. Bilingual,
# because a skill follows the language its reader works in.
PLATITUDES = [
    # Chinese
    "高度重视", "深入理解", "全面掌握", "有效提升", "不断优化", "至关重要",
    "关键在于", "综合考虑", "灵活运用", "具体情况具体分析", "因人而异",
    "因地制宜", "根据实际情况", "做好准备", "保持良好", "注意细节",
    "提高效率", "增强意识", "科学合理",
    # English
    "it is important to", "it's important to", "best practices",
    "leverage synergies", "holistic approach", "think outside the box",
    "be mindful", "strive to", "as appropriate", "as needed basis",
    "cutting-edge", "seamlessly integrate", "robust solution",
    "carefully consider", "keep in mind that", "depending on the situation",
]

# Unfinished markers. Case-sensitive on purpose: lowercase "xxxx" is a common
# redaction in source material (a phone number like 0571-8888xxxx, an address
# like xx Road). That is a real fact from the material, not an unfinished note.
# Only conventional uppercase markers count, and they must stand alone rather
# than run into digits or letters, so redactions like 8888XXXX do not trip it.
PLACEHOLDER_PATTERNS = [
    (r"\bTODO\b", "TODO"),
    (r"\bTBD\b", "TBD"),
    (r"\bFIXME\b", "FIXME"),
    (r"(?<![0-9A-Za-z\-_])X{3,}(?![0-9A-Za-z])", "XXX"),
    (r"待补", "待补"),
    (r"待填", "待填"),
    (r"<插入", "<插入"),
    (r"\[插入", "[插入"),
    (r"(?i)lorem ipsum", "lorem ipsum"),
    (r"(?i)\bfill me in\b", "fill me in"),
]

# Machine-local path traces. A skill carrying these breaks on any other machine.
LEAK_PATTERNS = [
    r"/sessions/[a-z\-]+/",
    r"[A-Z]:\\Users\\",
    r"/home/[a-z_]+/",
    r"/Users/[a-z_]+/",
    r"file:" + r"///",   # split so this source file is not its own violation
]

TRIGGER_HINTS = [
    "当用户", "当我", "当需要", "时使用", "适用于", "调用本",
    "use this skill", "use when", "when the user", "trigger",
]

# Condition words: a rough proxy for "is this rule executable".
CONDITION_WORDS = re.compile(
    r"(当|若|如果|一旦|除非|凡是|只要|遇到|超过|低于|不足|以上|以内|"
    r"\bif\b|\bwhen\b|\bunless\b|\bwhenever\b|\bexceeds?\b|\bbelow\b|"
    r"\bonce\b|\bafter\b|\bbefore\b)", re.I)


def est_tokens(s: str) -> int:
    """Rough token count. CJK is counted once, not twice."""
    cjk = len(CJK.findall(s))
    return int(cjk * 1.05 + (len(s) - cjk) / 3.6)


def strip_code(s: str) -> str:
    """Remove fenced blocks and inline code.

    Filler and unfinished markers belong to prose only. Inside code blocks
    these strings legitimately appear: a validator's own blacklist, a template
    skeleton meant to be filled in, a bad-example/good-example pair. Checking
    them there produces false positives, and a false positive pressures the
    author into deleting a useful example, which is worse than a miss.

    Fences must be line-anchored. Per CommonMark a triple backtick appearing
    mid-line does not close a block; a non-anchored pattern mis-pairs whenever
    such an inline run occurs an odd number of times.

    Path leaks deliberately skip this function and are checked globally,
    because a leak almost always sits inside a code block.
    """
    s = re.sub(r"^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?^[ \t]*\1[ \t]*$",
               "\n", s, flags=re.S | re.M)
    s = re.sub(r"^[ \t]*(`{3,}|~{3,})[^\n]*\n.*\Z", "\n", s, flags=re.S | re.M)
    s = re.sub(r"`[^`\n]+`", " ", s)
    return s


def _unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        v = v[1:-1]
        v = v.replace('\\"', '"').replace("\\'", "'")
    return v


def parse_frontmatter(text: str):
    """Return (fields, body, error). Uses PyYAML when available, else a
    minimal parser covering the two fields that matter."""
    if not text.startswith("---"):
        return None, text, "SKILL.md must open with YAML frontmatter (line 1 is ---)"
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if not m:
        return None, text, "frontmatter has no closing --- line"
    raw, body = m.group(1), m.group(2)
    try:
        import yaml  # optional
        data = yaml.safe_load(raw)
        if isinstance(data, dict):
            return {str(k): data[k] for k in data}, body, None
    except ImportError:
        pass
    except Exception as e:
        return None, body, "frontmatter YAML failed to parse: %s" % e
    fields, key = {}, None
    for line in raw.split("\n"):
        m2 = re.match(r"^([A-Za-z_][\w\-]*)\s*:\s*(.*)$", line)
        if m2:
            key = m2.group(1)
            fields[key] = _unquote(m2.group(2))
        elif key and line.strip():
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return fields, body, None


class Report:
    def __init__(self):
        self.errors, self.warns, self.notes = [], [], []

    def err(self, m):
        self.errors.append(m)

    def warn(self, m):
        self.warns.append(m)

    def note(self, m):
        self.notes.append(m)

    def dump(self):
        for m in self.errors:
            print("  ERROR  %s" % m)
        for m in self.warns:
            print("  WARN   %s" % m)
        for m in self.notes:
            print("  info   %s" % m)


def validate(target: Path, r: Report):
    if target.is_file():
        skill_file, skill_dir = target, target.parent
        expect_dirname = False
    else:
        skill_file, skill_dir = target / "SKILL.md", target
        expect_dirname = True
        if not target.is_dir():
            r.err("no such path: %s" % target)
            return
    if not skill_file.is_file():
        r.err("missing SKILL.md")
        return

    text = skill_file.read_text(encoding="utf-8", errors="replace")
    fm, body, ferr = parse_frontmatter(text)
    if ferr:
        r.err(ferr)
    if fm is None:
        return

    extra = [k for k in fm if k not in ("name", "description")]
    if extra:
        r.warn("frontmatter carries non-portable field(s) %s; host support "
               "varies and a stray field can break parsing" % ", ".join(extra))

    name = fm.get("name")
    if not name:
        r.err("frontmatter has no name")
    else:
        name = str(name)
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
            r.err("name must be lowercase kebab-case (got %r)" % name)
        if len(name) > 64:
            r.err("name exceeds 64 characters")
        if name.endswith(("-summary", "-notes", "-digest")):
            r.warn("name ends in %r, which reads like a summary rather than a "
                   "capability; describe what it does instead" % name.split("-")[-1])
        if expect_dirname and name != skill_dir.name:
            r.warn("name (%s) differs from directory (%s); most hosts load by "
                   "directory name" % (name, skill_dir.name))

    # description decides whether the skill is ever reached.
    desc = fm.get("description")
    if not desc:
        r.err("frontmatter has no description — this is the only field kept "
              "resident, so without it the skill never triggers")
    else:
        desc = str(desc)
        dl = len(desc)
        if dl < 40:
            r.err("description is %d characters, too short to state a trigger" % dl)
        if dl > 1024:
            r.err("description exceeds 1024 characters; some hosts truncate")
        elif dl > 600:
            r.warn("description is long (%d chars); aim under 600" % dl)
        low = desc.lower()
        if not any(h.lower() in low for h in TRIGGER_HINTS):
            r.warn("description states no trigger condition (\"Use when…\" / "
                   "\"当用户…时使用\"); routing hit rate will be poor")
        if re.match(r"^\s*(I |I'm|我|This is|这是)", desc):
            r.warn("prefer a third-person description over first person")
        if not (CJK.search(desc) and re.search(r"[a-z]{3,}", low)):
            r.note("description is single-language; adding trigger words in a "
                   "second language raises cross-language hit rate")

    btok = est_tokens(body)
    r.note("body ~%d tokens" % btok)
    if btok < 150:
        r.err("body is only %d tokens; that is not a usable skill" % btok)
    elif btok > 6000:
        r.warn("body ~%d tokens is heavy; move long tables and cases out or cut"
               % btok)

    prose = strip_code(body)

    hits = []
    for p in PLATITUDES:
        n = len(re.findall(re.escape(p), prose, re.I))
        if n:
            hits.append((p, n))
    if hits:
        total = sum(n for _, n in hits)
        shown = ", ".join("%s x%d" % (p, n)
                          for p, n in sorted(hits, key=lambda x: -x[1])[:6])
        msg = "%d filler phrase(s): %s" % (total, shown)
        if total >= 6:
            r.err(msg + " — this much filler means nothing was distilled")
        else:
            r.warn(msg + " — replace each with a concrete action")

    for pat, label in PLACEHOLDER_PATTERNS:
        m = re.search(pat, prose)
        if m:
            r.err("unfinished marker %r in prose (matched %r). If this is a "
                  "redaction from the source, lowercase it or label it as such"
                  % (label, m.group(0)))

    for pat in LEAK_PATTERNS:
        m = re.search(pat, text)
        if m:
            r.err("machine-local path %r; a distributable skill needs relative "
                  "paths" % m.group(0))

    bullets = [l for l in body.split("\n")
               if re.match(r"^\s*(?:[-*+]|\d+[.)])\s+\S", l)]
    if bullets:
        cond = sum(1 for b in bullets if CONDITION_WORDS.search(b))
        ratio = cond / len(bullets)
        r.note("%d bullets, %d carry a trigger/condition (%.0f%%)"
               % (len(bullets), cond, ratio * 100))
        if ratio < 0.15:
            r.warn("most bullets state no condition, so this reads as a "
                   "knowledge summary rather than executable rules")
    else:
        r.note("no bullets found (prose-only structure)")

    for m in re.finditer(r"(?:\]\(|`|\s)((?:references|scripts|assets)/[\w\-./]+)",
                         body):
        rel = m.group(1)
        if not (skill_dir / rel).exists():
            r.err("body references a file that does not exist: %s" % rel)

    if expect_dirname:
        for sub in ("references", "scripts", "assets"):
            d = skill_dir / sub
            if not d.is_dir():
                continue
            for f in sorted(d.rglob("*")):
                parts = f.relative_to(skill_dir).parts
                if any(p in {"__pycache__", ".git", ".ipynb_checkpoints"}
                       for p in parts):
                    continue
                if f.suffix in {".pyc", ".pyo"} or f.name.startswith("."):
                    continue
                if f.is_file():
                    rel = f.relative_to(skill_dir).as_posix()
                    if rel not in body:
                        r.warn("%s exists but SKILL.md never mentions it; the "
                               "model will not guess to read it" % rel)

    if not re.search(r"(来源|出处|摘自|依据|source|anchor|\[\[p?\d)", body, re.I):
        r.warn("no traceability marker anywhere; later you cannot tell a "
               "source claim from something the model invented")

    for f in sorted(skill_dir.rglob("*.py")) if expect_dirname else []:
        try:
            compile(f.read_text(encoding="utf-8", errors="replace"), str(f), "exec")
        except SyntaxError as e:
            r.err("syntax error in %s: %s" % (f.relative_to(skill_dir), e))


GOOD = '''---
name: "negotiation-tactics"
description: "Concrete moves for pricing and contract negotiation: opening
order, anchor setting, conditional trades. Use when the user mentions
negotiating, a counteroffer, asking for a raise, or a final offer.
当用户提到谈判、报价、砍价时使用。Not for emotional conflict mediation."
---

# Negotiation tactics

Changes what you do when the other side declares a final number, concedes
too fast, or brings a second decision-maker into the room late.

## When this applies
Commercial terms with a counterparty: price, delivery, scope, salary. Not
for disputes where the goal is repairing a relationship rather than terms.

## Rules
- When both sides are unpriced and you are unsure of market rates, let them
  open first. Exception: if you hold clearly better information, anchor high
  and justify the number in the same sentence.
- When they say "this is final", do not argue the number. Ask for a
  conditional trade: "if delivery slips two weeks, can the price move?"
  A final number is usually final only against the current scope.
- If they concede more than 15% in one step, stop pressing and re-scope.
  A large fast concession means the opening was fictional, so the floor is
  lower than the moves suggest; pressing invites a walk-away instead.
- When a new decision-maker appears after terms are agreed, restate the
  agreed points and get an explicit yes before discussing anything new.
  Unless you re-anchor, the second party negotiates from your last position.
- Before any call, write down the number at which you stop. Unless it is
  written before the call, the number moves during it.

## Numbers worth remembering
| Signal | Threshold | What it means |
|---|---|---|
| Single-step concession | over 15% | Opening was fictional; re-scope |
| Silence after your offer | over 8 seconds | They are computing, not refusing |

Source: Getting to Yes, ch. 2 [[p31]]
'''


def _case(tmp: Path, name: str, text: str):
    d = tmp / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(text, encoding="utf-8")
    r = Report()
    validate(d, r)
    return r


def self_test() -> int:
    """Regression suite for the checker itself.

    Each case pins a behaviour that a plausible edit could silently break.
    The false-positive cases matter as much as the catches: a checker that
    flags a redacted phone number or an in-code example is one that authors
    will route around.
    """
    tmp = Path(tempfile.mkdtemp(prefix="skillcheck-"))
    fails, total = [], 0

    def check(label, cond):
        nonlocal total
        total += 1
        if not cond:
            fails.append(label)

    r = _case(tmp, "negotiation-tactics", GOOD)
    check("clean skill passes", not r.errors)

    r = _case(tmp, "bad-name", GOOD.replace('"negotiation-tactics"', '"Bad_Name"'))
    check("non-kebab name errors",
          any("kebab" in e for e in r.errors))

    r = _case(tmp, "no-desc", re.sub(r'description:.*?---',
                                     '---', GOOD, flags=re.S))
    check("missing description errors",
          any("no description" in e for e in r.errors))

    r = _case(tmp, "filler", GOOD.replace(
        "## Rules",
        "## Rules\n\nIt is important to keep in mind that best practices "
        "carefully consider a holistic approach and strive to be mindful "
        "as appropriate.\n"))
    check("filler in prose errors", any("filler" in e for e in r.errors))

    fenced = GOOD.replace("## Rules", "## Rules\n\n```python\n"
                          "BAD = ['it is important to', 'best practices']\n"
                          "# TODO handled elsewhere\n```\n")
    r = _case(tmp, "fenced-filler", fenced)
    check("filler inside a fence is ignored",
          not any("filler" in e or "TODO" in e for e in r.errors))

    r = _case(tmp, "todo", GOOD.replace("## Rules", "## Rules\n\nTODO write this\n"))
    check("TODO in prose errors", any("TODO" in e for e in r.errors))

    r = _case(tmp, "redacted", GOOD.replace(
        "Source:", "Front desk 0571-8888xxxx, xx Road 128.\n\nSource:"))
    check("lowercase redaction does not error",
          not any("unfinished" in e for e in r.errors))

    r = _case(tmp, "xxx", GOOD.replace("## Rules", "## Rules\n\nPrice: XXX\n"))
    check("uppercase XXX errors", any("XXX" in e for e in r.errors))

    r = _case(tmp, "thin", '---\nname: "thin"\ndescription: "A skill that does '
              'a thing. Use when the user asks for the thing to be done."\n'
              '---\n\n# Thin\n\nToo little here.\n')
    check("near-empty body errors", any("not a usable skill" in e for e in r.errors))

    r = _case(tmp, "no-conditions", '---\nname: "no-conditions"\ndescription: '
              '"Notes on a topic worth reading. Use when the user asks about '
              'the topic in question."\n---\n\n# Notes\n\n'
              + "".join("- Fact number %d about the subject matter.\n" % i
                        for i in range(1, 41))
              + "\nSource: somewhere\n")
    check("condition-free bullets warn",
          any("no condition" in w for w in r.warns))

    r = _case(tmp, "leak", GOOD.replace(
        "## Rules", "## Rules\n\n```bash\ncat /home/alice/notes.md\n```\n"))
    check("path leak inside a fence still errors",
          any("machine-local path" in e for e in r.errors))

    odd = GOOD.replace("## Rules",
                       "## Rules\n\nAn inline ``` run appears once here.\n\n"
                       "```text\nit is important to\n```\n")
    r = _case(tmp, "odd-fence", odd)
    check("odd inline fence run does not break stripping",
          not any("filler" in e for e in r.errors))

    r = _case(tmp, "extra-field",
              GOOD.replace('name: "negotiation-tactics"',
                           'name: "negotiation-tactics"\nversion: 2'))
    check("non-portable frontmatter field warns",
          any("non-portable" in w for w in r.warns))

    print("self-test: %d/%d passed" % (total - len(fails), total))
    for f in fails:
        print("  FAILED  %s" % f)
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", nargs="?", help="skill directory or SKILL.md")
    ap.add_argument("--strict", action="store_true", help="warnings fail too")
    ap.add_argument("--self-test", action="store_true",
                    help="run the checker's own regression suite")
    args = ap.parse_args()

    if args.self_test:
        sys.exit(self_test())
    if not args.target:
        ap.error("give a skill directory or SKILL.md, or use --self-test")

    t = Path(args.target).expanduser().resolve()
    print("checking %s" % t)
    r = Report()
    validate(t, r)
    r.dump()

    print("-" * 60)
    print("ERROR %d / WARN %d" % (len(r.errors), len(r.warns)))
    if r.errors:
        print("verdict: fail. Fix the errors before packaging.")
        sys.exit(1)
    if r.warns and args.strict:
        print("verdict: fail under --strict.")
        sys.exit(2)
    print("verdict: structural checks pass. The self-audit and red-team in "
          "SKILL.md still have to pass too.")


if __name__ == "__main__":
    main()
