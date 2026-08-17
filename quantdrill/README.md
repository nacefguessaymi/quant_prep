# quantdrill

Offline timed drills for mental-math trading assessments. Pure standard
library, no dependencies, no network, no practice site that might be
down on the morning you need it.

```bash
cd quantdrill-pkg
pixi install                       # runtime env (analysis layer)
pixi install -e dev                # + ruff, basedpyright, mypy, pytest

pixi run drill                     # 80 arithmetic items, 8 minutes
pixi run tables                    # 40 pure-recall flashcards, 4 minutes
pixi run seq                       # 26 sequences, 25 minutes
pixi run odds                      # 20 odds conversions, 10 minutes
pixi run sim                       # all three sections back to back
pixi run stats                     # polars trend + family diagnostics
pixi run check                     # verify every generated answer
pixi run -e dev all                # lint + types + tests + check
```

The drill loop is standard library only and never imports polars,
pydantic, or loguru, so `python -m quantdrill 80in8` works with no
environment at all:

```bash
python -m quantdrill 80in8          # 80 arithmetic items, 8 minutes
python -m quantdrill numberlogic    # 26 sequences, 25 minutes
python -m quantdrill odds           # 20 odds/probability conversions, 10 minutes
python -m quantdrill tables         # 40 pure-recall flashcards, 4 minutes
python -m quantdrill full           # all three sections back to back
python -m quantdrill log            # plain score history, no deps
python -m quantdrill selftest       # verify every generated answer
```

Overrides: `--items N`, `--minutes M`, `--seed S`, `--no-log`, `--only DRILL`.

## Layout

```
quantdrill/
  items.py       Item, answer parsing, tolerance      stdlib
  arithmetic.py  80-in-8 item bank                    stdlib
  sequences.py   NumberLogic item bank                stdlib
  odds.py        Beat the Odds item bank              stdlib
  tables.py      pure-recall flashcards               stdlib
  runner.py      timed loop, scoring, inline report    stdlib
  store.py       jsonl append, two grains             stdlib
  checks.py      prompt-vs-answer verification        stdlib
  cli.py         argparse entry, lazy analysis import stdlib
  schema.py      pydantic models, validate on read    pydantic
  analyze.py     trend + family diagnostics           polars, loguru
tests/           pytest over the shared checkers
```

The split is deliberate. Everything the drill loop touches is standard
library, because a solve failure or a bad import thirty seconds before a
timed sitting costs the sitting. `analyze` is imported lazily inside the
`stats` branch and nowhere else — if the env is broken you find out while
looking at numbers, not while trying to start.

Same reasoning applies to writes: `store` appends plain json mid-drill and
never validates, while `schema` validates on *read*, where a bad row is
worth catching and being slow costs nothing. `pixi run stats` logs and
drops any row that fails validation rather than poisoning the frame.

Two files at two grains in `$quantdrill_HOME` (default `~/.quantdrill`):

- `attempts.jsonl` — one row per item. Everything is derived from this.
- `sessions.jsonl` — one row per sitting, counts stored not derived, so a
  truncated attempts file can't quietly rewrite history.

Per-attempt grain is what makes polars worth it: "which family is slow
*and* wrong, and is it improving across sittings" is a two-key group_by,
not a nest of dicts.

## How the session behaves

- **Enter alone skips**, worth 0. One keystroke, zero cost, no thinking.
- **Wrong answers are −1.** Blind guessing is negative EV.
- `q` ends early. Ctrl-C is safe.
- Answers accept integers, decimals, or fractions — `0.375` and `3/8`
  both pass. Where a prompt says *3 dp*, tolerance is ±0.001.
- The remaining clock is printed on every line, so pace is always visible.

The report gives raw score, accuracy on attempted, median seconds per
item, a per-family table sorted worst-first, and a list of misses with
correct answers.

## Why the per-family table is the point

The failure mode across your last three assessments was not missing
concepts — it was last-step arithmetic under a clock. A raw score tells
you that happened; the family table tells you *where*. If
`frac_to_dec` shows 4.8s median while `mult_2x1` shows 2.1s, the
sevenths and elevenths are still being computed rather than recalled,
and that's a memorization job, not a practice job.

## Three-day schedule

Deadline is Thursday 8/20. Sit it Tuesday or Wednesday — never Thursday,
because that's where a proctoring or browser failure becomes fatal.

**Sunday (today)**

1. `tables` × 3. Target: median under 2.0s, zero wrong. This is the
   foundation; do it before anything timed.
2. `80in8` × 1 cold, for a baseline. Write the number down.
3. `numberlogic` × 1. Sequences are a separate skill and 26-in-25 is a
   completely different pressure from 80-in-8.
4. `odds` × 1. This section is small and almost entirely conversion
   fluency, so it goes from weak to solid faster than any other.

**Monday**

- `tables` × 2, morning.
- `80in8` × 3, spaced through the day. Target a raw score above your
  Sunday baseline plus 10, with accuracy on attempted above 90%.
- `numberlogic` × 2, `odds` × 1.
- Review the family table after each run. One fix per run, not five.

**Tuesday**

- `tables` × 1 and `80in8` × 1 as a warmup, then sit the real thing.
  Don't drill for hours immediately beforehand — fatigue costs more than
  the last few reps buy.

## Scoring policy, which matters as much as speed

With +1/−1, the correct policy is: **answer or skip, no third option.**
If an item hasn't resolved in about four seconds, hit Enter and move.
Never guess to fill.

This is the one assessment where the "re-read the target before locking
in" habit is wrong. There's no time for it at six seconds an item. The
habit for this test is different and you should practice it explicitly:
commit or abandon, immediately.

## Recall tables — memorize, don't compute

**Squares 11–30**

| n | n² | n | n² |
|---|---|---|---|
| 11 | 121 | 21 | 441 |
| 12 | 144 | 22 | 484 |
| 13 | 169 | 23 | 529 |
| 14 | 196 | 24 | 576 |
| 15 | 225 | 25 | 625 |
| 16 | 256 | 26 | 676 |
| 17 | 289 | 27 | 729 |
| 18 | 324 | 28 | 784 |
| 19 | 361 | 29 | 841 |
| 20 | 400 | 30 | 900 |

**Cubes** 8, 27, 64, 125, 216, 343, 512, 729, 1000, 1331, 1728

**Powers of two** 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384,
32768, 65536

**Reciprocals**

| 1/3 | 1/6 | 1/7 | 1/8 | 1/9 | 1/11 | 1/12 | 1/16 |
|---|---|---|---|---|---|---|---|
| .333 | .167 | .143 | .125 | .111 | .0909 | .0833 | .0625 |

Sevenths cycle the same six digits — 142857 — starting at a different
place each time: 1/7 = .142857, 2/7 = .285714, 3/7 = .428571,
4/7 = .571428, 5/7 = .714285, 6/7 = .857142. Learn the cycle once
instead of six decimals. Elevenths are two-digit repeats: 1/11 = .0909,
2/11 = .1818, 3/11 = .2727, and so on. Ninths are single-digit repeats.

**Shortcuts**

- `×11` — add adjacent digits inward: 43 × 11 → 4, 4+3, 3 → 473
- `×9` — ×10 then subtract one copy
- `×15` — ×10 plus half of that
- `×25` — ÷4 then ×100
- `×99`, `×101` — ×100 then adjust by one copy
- Complement subtraction — 10000 − 3874: subtract each digit from 9 and
  the last from 10 → 6126. No borrowing.
- `x is what % of y` — recognize the common ratios rather than dividing.

**Odds ↔ probability**

Odds against *a:b* means P = b/(a+b). So 3:1 against is 0.25, 5:2
against is 2/7 ≈ 0.286, evens is 0.5. Decimal odds *d* imply P = 1/d.
A two-way book's overround is the two implied probabilities summed,
minus one.

The single most common error here is answering the wrong side of the
question — probability the event happens versus doesn't. The drill mixes
both deliberately.

## Notes

Section counts and timings in the presets are the commonly reported
shapes, not confirmed figures, and they drift by recruiting cycle. If
the real assessment shows different numbers, override with `--items` and
`--minutes` and keep the rest.

`quantdrill.checks` re-derives every answer from the printed prompt string
using parsers that never touch the generators. It is the shared source of
truth for two runners: `pixi run -e dev test` under pytest, and
`pixi run check` with no dependencies at all. Run either after editing an
item bank — a prompt that disagrees with its stored answer would train you
into an error, which is the one bug in a tool like this that is worse than
no tool. It has already caught one: `ratio_then_add` could land on a fixed
point and emit a constant sequence with no findable rule.
