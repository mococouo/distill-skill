---
name: "distill-skill"
description: "Distill any source material — a book, manual, brochure, paper, spec sheet, datasheet, table, or an existing skill — into one or more reusable, installable skills. Use when the user supplies a PDF/EPUB/DOCX/image/text document and asks to turn it into a skill, extract its essence, make it callable, generate a skill from it, or judge whether the material is worth turning into a skill at all. 当用户要求把书籍、手册、宣传单、论文提炼成 skill 或做成技能时同样适用。"
---

# Material → skill distiller

Turn a document into one or more skills that change a host's behavior once installed (model CLI, desktop app, agent). Each output is **a single SKILL.md** by default. Reading and parsing files is the host's job; this skill starts from the content the host already handed you, and covers intake checks, distillation, and quality gates.

## 0. The one test that matters: distilling ≠ summarizing

A summary answers "what does this material say." A distillation answers "after reading it, what do I do differently, and in which situations." The first is knowledge. Only the second is a skill.

Every candidate line must pass the **delta test**. All three, or cut it:

1. Would a strong model that never read this material do it anyway? If yes → cut.
2. Does it change the output of a specific decision? If you cannot name the change → cut.
3. Strip the qualifiers. Is what remains a truism that holds in any domain? If yes → cut.

The parts most likely to get copied into a skill are the least useful: aphorisms, chapter titles, quotations, "X matters a lot." Hunt for these instead:

- Thresholds and numbers: how long, how many, above what value you switch approach.
- Counterintuitive exceptions: "normally A, but under B you must invert it."
- Failure modes and their cost: what breaks, and how to spot it early.
- Decision order: what comes first, and why it cannot be reversed.
- Verbatim wording: scripts, phrasings, naming worth preserving word for word.
- Contrasts with common practice: "most people do X, this material argues Y" is a rich delta seam.

## 1. Pipeline

Check the intake → pick an extraction mode → read closely, logging units → run the delta test and set a tier → write it → self-audit + red team + validate.

## 2. Step 1 — check what you actually received

Recognition and parsing belong to the host. By the time the material reaches you it is usually text already, so do not redo OCR and do not redo format conversion. What you do is check it: is this complete, is it deformed?

Three checks. If any fails, **go back to the user; never fill the gap yourself**:

1. **Completeness** — if you see `[truncated]`, "...", a body that stops mid-argument, chapter numbers that jump (3 straight to 7), or entries in the table of contents with no matching body, it was cut short.
2. **Fidelity** — are tables still tables (flattened into lines, they lose row/column relations)? Did bold, boxes, and "Note/Warning" callouts survive? Is the fine print, the terms, the expiry date still there? These are exactly what tells you which rule outranks which, so losing them makes you promote a minor rule to the trunk.
3. **Volume** — estimate tokens: CJK chars × 1.05 + (remaining chars ÷ 3.6). Plan reading batches of roughly 12000 tokens each.

When you find a gap, say what is missing and where: "chapter 4 stops at 4.2," "the price table on page 12 arrived as flat text and the columns no longer line up — please paste it again or send me an image of that page." **Ask whenever you are unsure; do not use domain knowledge to round out the picture.** Anything you invent enters the skill wearing the material's authority, and that is the hardest contamination to catch later.

If the material is a scan or a photo and the host produced no text, that is also a question for the user. Which recognition path to use depends on what exists on their machine (their own OCR, a cloud API, the host's own image reading) and is out of scope here.

Once intake passes, watch these spots: complete table rows and columns, numbers with units, anything boxed or bold, fine print and expiry dates in the footer (**a brochure's real value often lives here**), and arrow order in diagrams, which is frequently the only place a sequence is stated.

## 3. Step 2 — classify the material, pick an extraction mode

Pick one primary mode per document. You may note a secondary mode. Do not extract in a blend:

| Material | Primary mode | Output shape |
|---|---|---|
| Runbooks, tutorials, SOPs | Procedure | Step sequence + checklist + troubleshooting table |
| Theory, ideas, argument books | Judgment | Decision heuristics + mental models + triggers |
| Style, voice, writing books | Style | Micro-techniques + good/bad example pairs |
| Reference works, regulations | Lookup | Fact tables + when to consult them |
| Brochures, product pages | Fact card | Specs, prices, limits, validity, contacts |
| Papers, research reports | Judgment | Findings + their boundary conditions + reusable method + key numbers |
| Manuals, product/marketing booklets | Procedure + Lookup | Steps + troubleshooting table + restrictions |
| Tables, data files | Lookup | Field definitions + value ranges + how anomalies are handled |
| An existing skill | Rework | See section 10 |

How to read each. **Manuals**: "Note," "Warning," and "Common mistakes" callouts carry the highest delta — the author wrote them after watching something go wrong; for ordering constraints, ask "can these be swapped," and when they cannot, record why; the model already knows the normal happy path, so the troubleshooting table and the restrictions are the valuable part. **Theory books**: extract decision heuristics, not concept definitions — if a concept changes no action it has only named a phenomenon; the judgment an author keeps re-proving with different cases is the trunk. **Style books**: pair every technique with a good and a bad example, since "be vivid" alone does nothing, and keep sample sentences verbatim. **Reference works**: the value sits in easily misremembered exceptions, version differences, and knowing when to look something up. **Brochures**: drop slogans and adjectives, keep only what common sense could not have produced. **Papers**: extract "under what conditions does this finding hold," not the literature review; sample size, confidence intervals, and the control arms that failed are the point; copy every finding together with its boundary conditions (sample, setting, time range) or it will be misused as a universal law. **Tables**: do not paste the whole table, extract "what you need to know before reading this table" — same-name-different-meaning field definitions, units, value ranges, and how gaps and anomalies are treated.

## 4. Step 3 — read closely, log one unit at a time

Read long material in batches of roughly 12000 tokens; do not try to swallow it whole. Before each batch, decide how you will write position anchors: page numbers where you have them (`[[p12]]`), chapter names for EPUB, otherwise a section heading or a short verbatim phrase.

Read in order and **write down that batch's units the moment you finish it**. Do not read the whole book and then recall — recall drops detail and pushes the model toward truisms. Consolidate every 3–4 batches: when the same rule recurs across chapters, merge it into one unit with several anchors (recurrence is itself an importance signal); when two units contradict, keep the better-argued one and note the differing condition. If two consecutive batches yield no new units, you have reached the case-study restatement and can skim faster.

Log four fields per unit:

```
- rule: when they say "this is our final offer," do not push back on price; ask for a
  trade ("if we extend delivery by two weeks, can the number move?")
  trigger: counterparty states a final offer and refuses to move on price
  source: [[p3]]
  delta: high — the default reactions are argue or accept; a conditional trade is a third path
```

Drop any unit whose `trigger` you cannot write. The `delta` field must state what changed; it is the strongest defense against padding in the whole process.

**Anchor discipline is not bureaucracy.** The biggest distortion risk in distilling is the model writing its own domain knowledge into the skill as if the material said it, and anchors are the only way to check afterward. Sampling 3 rules at random and verifying them against the source is the highest-yield quality check available. Keep only a few anchors in the finished skill (disputed points, exact figures, verbatim scripts) and drop the rest to save tokens.

Use only what the material actually contains. Where an inference is genuinely needed, label it as an inference and keep it separate from the material's own claims.

## 5. Step 4 — run the delta test, tier by surviving units

Tiering is set by **how many units survived**, not by the source's page count. If a 600-page book leaves 4 units standing, ship MICRO and say so.

| Surviving units | Tier | Output |
|---|---|---|
| 0–2 | NO-SKILL | Do not build one. Hand over a one-page fact card and explain why it is not worth it |
| 3–9 | MICRO | One SKILL.md, body under 80 lines |
| ≥10 with structure | FULL | One SKILL.md, body ≤6000 tokens |

**One source can yield several skills**; the mapping need not be one to one. Split if any of these holds: the trigger scenarios do not overlap (folding a manual's "installation" into its "troubleshooting" blurs the description boundary and misfires at both ends); the material carries two primary modes (a theory book with scripts embedded in it); the merged body would exceed 6000 tokens and splits cleanly along scenarios. Conversely, if the rules cross-reference each other and only hold when read together, or if one half would drop below 3 units, do not split — make it a section of the main skill. Each split-out skill runs the delta test and all three gates on its own, and each needs its own description written from scratch, not a copy with a few words changed.

Brochures land in NO-SKILL or MICRO almost every time. For a single page of slogans and a logo with not one usable parameter, say plainly that nothing can be distilled — that is worth more than manufacturing a skill. Where there are discount rules, eligibility limits, application conditions, or time windows, a MICRO fact card is genuinely useful.

## 6. Step 5 — write it

**The description is the choke point.** It is the only field that stays resident in context. The host sees it every turn and loads the body only after it hits; if the description is wrong, the body is never read no matter how good it is.

| Bad description | Why it fails |
|---|---|
| `Key takeaways from the book Getting to Yes` | Users do not say book titles, so it never fires |
| `Helps you communicate better in business` | No boundary, so it both over- and under-fires |
| `Negotiation tips` | Too short, no trigger conditions |

The shape that works: action + applicable situation + the user's own likely phrasing + negative boundary.

```yaml
description: "Concrete plays for pricing, haggling, and contract-term standoffs: offer order, anchor setting, and conditional trades. Use when the user mentions negotiating, quoting a price, haggling, asking for a raise, a contract discussion, or that the other side gave a final offer. Not for purely emotional conflict mediation."
```

Write triggers the way users actually speak ("they gave us a final offer"), not as abstract domain labels ("negotiation theory"). List triggers in every language your users write in, or cross-language questions will miss. Keep it 80–500 characters; past 600 some hosts truncate.

**name**: lowercase kebab-case, matching the directory name. Describe the capability, not the source — `negotiation-tactics` beats `getting-to-yes-summary`. A name ending in `-summary` is a tell that the author still thinks of it as a summary.

**Body**: write in **the user's working language**, not the material's — distilling a Chinese manual into a Chinese skill leaves an English-speaking user unable to read, and therefore unable to use it. Keep verbatim scripts, sample sentences, and terms in the original with a literal gloss alongside; quotations are the asset and translating them destroys it. Every rule carries its own trigger: `let the other side name a number first` is knowledge, while `when neither side has named a number and you are unsure of the going rate, let them go first` is executable, because it says when it does not apply. Absolute commands need boundaries: `never name the first number` is wrong precisely when you hold clearly better information and want a high anchor to set the frame. Copy every exception the material states, and label the obvious ones it omits as inferences. Keep numeric precision (`member price 30% off, first order only, valid through Mar 31`, not `a decent discount`). Preserve verbatim scripts in quotes — that is the asset a model cannot generate on its own. Use a table where something is looked up; use a numbered list only where order matters.

In MICRO, skip "Overview," "Background," and "Summary" shells — three headings on a 40-line skill dilute the density.

**Token budget**: a rule used in 5% of relevant tasks that occupies 10% of the body should be cut or compressed to one line. The usual causes of bloat are long transcribed case studies (compress to a one-line conclusion plus the anchor), the same rule restated across chapters, and background the model already knows.

**Cross-host compatibility**: use only `name` and `description` in frontmatter, since support for other fields varies and one of them may fail to parse. Use plain Markdown in the body, nothing host-specific. Never emit a machine-local absolute path (home directories, drive letters, the file protocol) — it breaks on the next machine. If you ship scripts, they must run on Python 3.8+ with the standard library alone.

## 7. Step 6 — three gates

**Self-audit.** Ask, one by one: with this skill removed, what specifically changes in the model's answers? If you cannot name three things, nothing was distilled. Does every rule carry a trigger? Is there anything "correct but useless" diluting the useful parts? Are the description's triggers phrases a user would really type? Sample 3 rules and check them against the source — is anything in there that the material never said? Is the same logic stated in two places?

**Red team.** Construct 3 scenarios that should fire and 2 that should not, install the skill, and run them. A miss is almost always the description's fault, not the body's — go rewrite the description and leave the body alone.

**Machine validation:**

```bash
python3 - <<'PY' path/to/SKILL.md
import re, sys, pathlib
t = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", t, re.S)
bad = []
if not m: bad.append("no valid frontmatter")
fm, body = (m.group(1), m.group(2)) if m else ("", t)
fence = "`{3,}"   # never write a literal triple backtick here: it closes the outer fence
prose = re.sub(r"(?m)^[ \t]*%s[^\n]*\n.*?^[ \t]*%s[ \t]*$" % (fence, fence),
               "\n", body, flags=re.S)          # strip code first; fences must start a line
name = re.search(r'name:\s*"?([^"\n]+)', fm)
desc = re.search(r'description:\s*"?(.+)', fm)
if not name or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name.group(1).strip()):
    bad.append("name must be kebab-case")
if not desc: bad.append("no description — without it the skill never fires")
else:
    d = desc.group(1)
    if len(d) < 40: bad.append("description too short to state a trigger")
    if len(d) > 600: bad.append("description too long; some hosts truncate")
    if not re.search(r"use when|当用户|当需要|时使用", d, re.I):
        bad.append("description states no trigger condition")
cjk = len(re.findall(r"[一-鿿]", body))          # do not count CJK twice
tok = int(cjk*1.05 + (len(body)-cjk)/3.6)
if tok > 6000: bad.append("body is %d tokens, heavy — compress" % tok)
for w in ["it is important to", "best practice", "as appropriate", "leverage synerg",
          "improve efficiency", "cutting-edge", "seamlessly", "根据实际情况", "至关重要"]:
    if w in prose.lower(): bad.append("empty phrase: %s" % w)
for w in ["TODO", "TBD", "FIXME", "待补", "待填"]:
    if w in prose: bad.append("unfinished marker: %s" % w)
bl = [l for l in body.split("\n") if re.match(r"^\s*(?:[-*+]|\d+[.)])\s+\S", l)]
if bl:
    c = sum(1 for b in bl if re.search(r"\bif\b|\bwhen\b|\bunless\b|\bonce\b|\babove\b|\bbelow\b|当|若|如果|一旦|除非", b, re.I))
    if c/len(bl) < 0.15: bad.append("items mostly lack triggers; reads as notes, not rules")
print("body ~%d tokens" % tok)
print("FAIL:\n" + "\n".join("  - "+x for x in bad) if bad else "structural checks passed")
PY
```

**Stripping code blocks before checking for empty phrases and unfinished markers is required**: sample code and fill-in templates in the body otherwise trip both checks. Verified.

Where the host has no shell, work the same list by hand: frontmatter holds only `name` and `description`; name is kebab-case; description is 80–500 characters and carries triggers in each language you support; body is under 6000 tokens; read through once for empty phrases, unfinished markers, and machine-local paths; count what share of list items carry a trigger, and below 15% you have written notes rather than rules.

## 8. Delivery

A single file is the default: hand over `SKILL.md`. Only split into `SKILL.md` plus sibling directories when the target host supports directories, and then two constraints are hard: SKILL.md sits at the top level, and every file in the subdirectories is referenced by relative path somewhere in the body — a file you never mention is a file the model will not go looking for.

To package a `.skill` (a zip with a different extension), zip the whole directory **from its parent**:

```bash
cd out && zip -r my-skill.skill my-skill/ -x '*__pycache__*' '*.DS_Store'
```

The difference is whether unzipping yields `my-skill/SKILL.md` or a loose `SKILL.md`; the latter will not install.

Where things go: in the Claude desktop app, hand the `.skill` to Claude and press Save skill. In Claude Code, `~/.claude/skills/<name>/` for global or `.claude/skills/<name>/` at a project root for one project. Other frameworks have no shared convention, so check their docs; the two common wirings are as a system prompt (body concatenated into the system prompt, description used for routing) or as a retrieval document (description embedded in a vector store, body injected on a hit). Past a certain number of skills the second is the only option, or the system prompt bursts. Restart the host so it rescans.

Then verify the install: ask something using a trigger from the description and look for something only the skill could supply — a specific threshold, a verbatim line, a counterintuitive exception. When it does not fire, the usual causes are an extra nested directory, a host that was not restarted, or a description too abstract to route, and the third is by far the most common.

For copyrighted material, do not ship the full text or long excerpts in the package. Rules and thresholds are facts and method, and travel fine; keep verbatim scripts at single-sentence length and cite the title and chapter.

## 9. Anti-patterns: this is how you end up with junk

- Restating the material chapter by chapter — that is a table of contents, not a skill.
- Piling up aphorisms with no triggers — the model cannot tell when to use them.
- Writing down what the model already knows — costs tokens, lowers signal.
- Absolute commands with no boundary — they produce wrong calls in the exception case.
- Using a book title or a domain name as the description — it will never fire.
- Padding to reach a tier — ship one MICRO page, or say nothing could be distilled.

## 10. When the input is itself a skill

An existing skill goes through the same pipeline; the damage just tends to concentrate in a few places. Check in this order:

1. **Description is abstract or named after its source** — the most common reason a skill never fires. Rewrite as action + situation + the user's own phrasing + negative boundary.
2. **Body reads as notes**, items with no triggers — add "when to use" to each, and delete the ones where you cannot.
3. **Truisms and aphorism piles** — run the delta test and cut. If fewer than 3 units survive, drop to MICRO, or say honestly that this skill is not worth keeping.
4. **Several non-overlapping scenarios in one skill** — split by the criteria in section 5.
5. **Absolute commands with no boundary** — add the exception, or demote to a default leaning.

The thresholds, verbatim scripts, and exceptions in the original are assets; keep them first. Structure and formatting need not survive. When you are done, red team the new version alongside the old and confirm there is no scenario that used to fire and now does not — that regression is the easiest one to introduce while rewriting a description.

## 11. Starting template

```markdown
---
name: "kebab-case-name"
description: "<what it does>. Use when the user <trigger 1>, <trigger 2>, <trigger in another language>. <Not for ...>"
---

# <Title>

<One line: which decisions this skill changes, and where>

## When to use

<When it applies, when it does not>

## Rules
- **<trigger>** → <executable action>. <exception or boundary>
- **<trigger>** → <executable action>

## Data / parameters
| Item | Value | Condition |
|---|---|---|

## Source
From <material title>, <chapters>. <Anchor anything disputed or worth re-checking>
```
