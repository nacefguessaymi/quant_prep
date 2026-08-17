# The assessment you actually have

Source: the reminder email for **US - QR Grad PhD 2026/2027**, deadline
**August 20, 2026**. ~1h39m total, breaks allowed between sections.

| # | Section | Time | Task | Covered before? |
|---|---|---|---|---|
| 1 | Beat The Odds | 25 min, capped per question | `pixi run odds` | partly, wrong shape |
| 2 | NumberLogic | 25 min | `pixi run seq` | yes |
| 3 | Likelihood-list | 25 min, capped per question | `pixi run rank` | **no** |
| 4 | Intervals | 15 min | `pixi run iv` | **no** |
| 5 | Orderbooks | 15 min | `pixi run books` | **no** |

**80-in-8 is not on this assessment.** Neither is Zap-N, and neither is a
coding round. Everything framed around "six seconds an item, commit or
abandon" belongs to a different Optiver screen. `pixi run drill` still
exists as arithmetic conditioning, but it is not a section.

## What that changes about how you sit it

**The re-read habit is correct here after all.** Beat The Odds and
Likelihood-list are capped *per question*, on the order of 60–90 seconds,
not six. Your documented failure mode — solving correctly and then
reporting an intermediate value instead of the quantity asked for — is the
single largest risk on this assessment, and at 90 seconds there is time
for the one-sentence re-read that fixes it. Use it.

**Estimation beats exact computation.** Beat The Odds is multiple choice
and asks for the closest option, so the work is to name the family, get
the magnitude, and snap to an option. Grinding an exact recursion is how
the clock runs out. The recurring families worth having as reflexes:
expected return time on an *n*-cycle is *n*; fair gambler's ruin from *k*
toward *N* is *k/N*; coupon collector is *n·H(n)*; and symmetry arguments
that let you cancel pairs instead of summing them.

**Likelihood-list asks for no numbers at all.** Three outcomes, ranked.
Dominance and symmetry get you most items without arithmetic: the
binomial peaks at *n*/2, two-dice ways are 6 − |7 − s|, geometric pmf
falls monotonically in *k*, more people can only lower P(all distinct),
and a joint probability is never larger than either conditional. That last
one is a free point that people lose by computing.

**Intervals has a derivable optimum, and it is not "play safe."** Score is
`lower/upper` when the true value is inside and 0 when it is not. Writing
the bracket symmetrically in log space with half-width *k*·σ, expected
score is `exp(-2kσ)·(2Φ(k) − 1)`, maximised where `φ(k) = σ(2Φ(k) − 1)`:

| your σ (log scale) | optimal *k* | expected hit rate | optimal upper/lower |
|---|---|---|---|
| 0.1 | 1.72 | 91% | 1.41× |
| 0.2 | 1.34 | 82% | 1.71× |
| 0.5 | 0.80 | 58% | 2.23× |
| 1.0 | 0.47 | 36% | 2.53× |

The width ratio barely moves across that whole range, which makes the
usable rule simple: **submit `upper/lower ≈ 2` — lower = guess/1.4, upper
= guess×1.4 — and accept that a fifth to a quarter of them will miss.** A
10× "safe" bracket scores 0.10 even when it contains the answer, so
sandbagging is nearly as bad as being wrong. Widen past 3× only when you
genuinely do not know the order of magnitude. If you finish the section
having hit every single question, you left points on the table.

**Orderbooks is two checks, repeated.** You buy at the ask and sell at the
bid, always. For each basket:

1. basket **bid** > sum of component **asks** → buy the parts, sell the basket
2. basket **ask** < sum of component **bids** → buy the basket, sell the parts

Nothing else. The generated boards are deliberately flat about half the
time, because the section is a detection task and assuming every board
pays is the way it farms you.

## Two things I do not know

The email does not state the scoring rule for any section. +1 correct /
−1 wrong / 0 skip is well documented for Optiver's probability and
sequence modules, and the drills assume it — but the email's own line,
"we value partial solutions," points the other way. **Read the on-screen
instructions for each section before you start it**, and if a section
turns out not to penalise wrong answers, answer everything rather than
skipping.

Item counts per section are also inferred, not given. The presets are
sized from the section time limits. Override with `--items` and
`--minutes` once the real thing tells you the truth.

## Two days

Today: `pixi run books` until the two checks are automatic — it is the
most mechanical section and the fastest to go from zero to solid. Then
`pixi run iv` twice, watching the hit rate rather than the score; you want
it landing near 75–80%, not 100%. Then one `pixi run rank`.

Tomorrow: `pixi run odds` and `pixi run seq` for the two sections you
already have, then sit it. Keep Thursday clear as the buffer for
proctoring or browser failure.
