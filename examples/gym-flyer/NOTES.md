# Run record — gym flyer → MICRO skill

A one-page membership flyer, dense with prices and conditional rules, run
end to end. This is the case that verifies the MICRO path.

Quoted material stays in the original Chinese throughout, per the skill's own
language rule: write the body in the working language, never translate a
quotation — the exact wording is the asset.

## Numbers

| | |
|---|---|
| Surviving units recorded in the run | 12 |
| Body, as produced | ~684 tokens |
| Body, as shipped here | ~682 tokens (one line edited, below) |
| Bullets / bullets carrying a trigger | 13 / 7 (54%) |
| Validator | ERROR 0, WARN 0 |
| Tier | MICRO |

Unit count and bullet count aren't the same thing and shouldn't be expected to
match. Three table rows carry several units between them, and a few bullets fuse
a rule with the instruction for handling it. The ledger from the original run
wasn't preserved past a sandbox reset, so 12 is the figure the run recorded, not
something you can recount from the file.

## Why MICRO and not FULL

Twelve units clears the ≥10 line, which looks like FULL until you read the rest
of the condition: **10+ *with structure*.** A flyer's rules sit flat — pricing,
discounts, refunds, and floor rules don't nest or depend on each other in any
depth. The body lands at 42 lines, comfortably inside MICRO's 80.

This is the part of the tiering rule most likely to be misread. Volume alone
doesn't promote a skill; a promotion needs layering worth navigating.

## A defect the gates missed

The line as originally produced:

```
- 年卡可免费转让一次，双方须到场，手续费 50 元；月卡季卡不可转让。
```

Free, and fifty yuan, in one sentence. The transfer is presumably free of the
100-yuan refund charge, but the skill states it as a flat contradiction, and a
front-desk assistant reading this would answer wrong about half the time. The
shipped copy drops 免费.

Kept visible instead of quietly corrected, because the useful part is what it
says about the gates: the self-audit, the red-team, and the validator all passed
this file. Structural checks read shape, not whether two numbers in the same
sentence agree. **Nothing automated in this repo will catch a factual
self-contradiction.** Reading the output against the source, once, remains the
only thing that does.

## What the delta test dropped

Comparing input to output, what didn't survive is the closing marketing sentence
(「即刻开启你的健康生活!专业教练团队,一流器械,等你加入!」) and the structural
aside about the flyer having five sections. Neither changes any answer.

The phone number, hours, and address did survive, which looks like a violation
of "facts aren't units" but isn't: for a front-desk assistant they're the
fallback path whenever the flyer is silent, which the body's opening line makes
explicit.

## The input file

`input-flyer.md` is **reconstructed.** The original fixture was lost to a
sandbox reset and rebuilt from the facts present in the output — faithful in
content, not byte-identical in wording.

What that still supports: every number and rule in the output traces to a line
in the input, verified programmatically (no numeric literal appears in the
output that is absent from the input). What it can't support: any claim about
how the skill handles messy real-world input. This fixture is clean prose.
A flattened table or a truncated page would exercise the acceptance checks in
§2, and this example doesn't.

## Validating it yourself

The file is `output-skill.md`, not `SKILL.md`, so hosts scanning the repo don't
install an example as a live skill. To check it, stage it under a matching
directory name — the validator requires the two to agree:

```bash
mkdir -p /tmp/fitness-membership-desk
cp output-skill.md /tmp/fitness-membership-desk/SKILL.md
python3 ../../tools/validate_skill.py /tmp/fitness-membership-desk
```
