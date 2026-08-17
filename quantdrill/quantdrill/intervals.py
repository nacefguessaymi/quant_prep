"""Item bank for the Intervals section.

You give a lower and an upper bound and the score is lower/upper when the
true value falls inside, zero when it does not. That makes this a
calibration game rather than an estimation game: a factor-of-10 bracket is
worth 0.10 even when it is right, so playing safe is nearly as bad as
being wrong.

The optimal width follows from the scoring rule. Writing the bracket
symmetrically in log space with half-width k times your log-scale
uncertainty sigma, the expected score is exp(-2*k*sigma) * (2*Phi(k) - 1),
and setting the derivative to zero gives phi(k) = sigma * (2*Phi(k) - 1).
Solved numerically that means:

    sigma ~ 0.2  (confident, right to ~20%)  ->  k ~ 1.34, aim to hit ~82%
    sigma ~ 0.5  (right to a factor of ~1.6) ->  k ~ 0.80, aim to hit ~58%
    sigma ~ 1.0  (right to a factor of ~2.7) ->  k ~ 0.47, aim to hit ~36%

The counterintuitive part is the direction: the *less* you know, the fewer
sigmas you should span. Intervals rewards deliberately missing a fair
share of the questions. A candidate who never misses is losing points.

The usable form of that result is that the optimal *width ratio* barely
moves with sigma at all — upper/lower comes out between about 1.4x and
2.6x across the whole range above. So the practical rule is not "count
sigmas", it is:

    submit upper / lower ~ 2, centred on your best guess:
    lower = guess / 1.4,  upper = guess * 1.4

and let roughly a quarter to a fifth of them miss. Widen past 3x only
when you genuinely do not know the order of magnitude.

Values are all order-of-magnitude anchors a physical scientist can derive
rather than recall, so the drill trains the derivation and not the trivia.
"""

from __future__ import annotations

import random
from fractions import Fraction as F

from .items import INTERVAL, Item

# (question, true value, unit, the anchor chain that gets you there)
_FACTS: tuple[tuple[str, float, str, str], ...] = (
    ("seconds in a 30-day month", 2_592_000, "s", "30 * 24 * 3600"),
    ("grams in a mole of water", 18, "g", "2*1 + 16"),
    ("molecules in a gram of water", 3.34e22, "molecules", "6e23 / 18"),
    ("atoms across a 1 nm gap", 4, "atoms", "1 nm / ~2.5 A bond"),
    ("residues in a 50 kDa protein", 450, "residues", "50000 / ~110 Da per residue"),
    ("base pairs in the human genome", 3.1e9, "bp", "3.1 Gbp, standard"),
    ("kcal to raise 1 L of water by 1 C", 1, "kcal", "definition of the calorie"),
    ("kJ in one kcal", 4.184, "kJ", "4.184 exactly"),
    ("kT at room temperature, in kJ/mol", 2.5, "kJ/mol", "RT = 8.314 * 298 / 1000"),
    ("kJ/mol in one kcal/mol", 4.184, "kJ/mol", "same conversion"),
    ("typical hydrogen bond energy", 20, "kJ/mol", "~5 kcal/mol"),
    (
        "water molecules in a 30 A cubic box",
        900,
        "molecules",
        "27000 A^3 / ~30 A^3 each",
    ),
    ("atoms in a small solvated MD system", 30_000, "atoms", "protein ~5k + water"),
    ("timesteps in a 1 microsecond MD run at 2 fs", 5e8, "steps", "1e-6 / 2e-15"),
    ("seconds in a year", 3.156e7, "s", "pi * 1e7 is the classic shortcut"),
    (
        "heartbeats in a human lifetime",
        2.5e9,
        "beats",
        "70/min * 3e7 s/yr * 80 yr / 60",
    ),
    ("cells in the human body", 3.7e13, "cells", "~1e13 to 1e14"),
    ("neurons in the human brain", 8.6e10, "neurons", "~1e11"),
    ("synapses per cortical neuron", 7000, "synapses", "1e3 to 1e4"),
    ("sampling rate for extracellular spikes", 30_000, "Hz", "30 kHz, Neuropixels"),
    ("width of an action potential", 1e-3, "s", "~1 ms"),
    ("diameter of a human hair", 7e-5, "m", "~70 microns"),
    ("wavelength of visible red light", 6.5e-7, "m", "650 nm"),
    ("Avogadro's number", 6.022e23, "1/mol", "6.022e23"),
    ("speed of light", 3e8, "m/s", "3e8"),
    ("mass of a proton in kg", 1.67e-27, "kg", "1.67e-27"),
    ("Boltzmann constant in J/K", 1.38e-23, "J/K", "1.38e-23"),
    ("pressure of one atmosphere in Pa", 101_325, "Pa", "1.013e5"),
    ("moles of gas in 22.4 L at STP", 1, "mol", "molar volume"),
    ("population of the United States", 3.4e8, "people", "~340 million"),
    ("population of Pittsburgh proper", 300_000, "people", "~0.3 M, metro ~2.4 M"),
    ("seconds a light-year is, divided by a year", 1, "ratio", "definitional"),
    ("distance to the Moon", 3.84e8, "m", "384,000 km"),
    ("radius of the Earth", 6.37e6, "m", "6371 km"),
    ("floating point ops in a 1 TFLOP-second", 1e12, "flops", "definition"),
    ("bytes in a gibibyte", 1.074e9, "bytes", "2^30"),
    ("2 to the 32nd power", 4.295e9, "", "4.29e9"),
    ("2 to the 64th power", 1.845e19, "", "1.8e19"),
    ("number of primes below one million", 78_498, "primes", "n/ln n = 1e6/13.8 = 72k"),
    ("seconds in a 90 minute assessment", 5400, "s", "90 * 60"),
    ("possible 5-card poker hands", 2_598_960, "hands", "C(52,5)"),
    (
        "orderings of a 52-card deck, as a power of ten",
        68,
        "orders of magnitude",
        "log10(52!) = 67.9",
    ),
    (
        "compounds in a mid-size virtual screening library",
        1e7,
        "compounds",
        "1e6 to 1e8",
    ),
    ("docking poses scored per CPU-hour", 300, "poses", "~10 s per pose"),
    ("energy of a photon at 500 nm, in eV", 2.48, "eV", "1240 / 500"),
    ("Reynolds number for a swimming bacterium", 1e-5, "", "very low, Stokes regime"),
    (
        "diffusion coefficient of a small protein in water",
        1e-10,
        "m^2/s",
        "~100 um^2/s",
    ),
    ("time for a protein to diffuse 1 micron", 5e-3, "s", "x^2 / 2D"),
)


def fermi(rng: random.Random) -> Item:
    question, value, unit, anchor = rng.choice(_FACTS)
    # No limit_denominator here: it rounds values like 1.67e-27 to exactly
    # zero, which silently makes every answer a miss. F(float) is exact.
    return Item(
        family="iv_fermi",
        prompt=f"{question}  [lower upper]",
        answer=F(value),
        unit=unit,
        kind=INTERVAL,
        note=anchor,
    )


def arithmetic_estimate(rng: random.Random) -> Item:
    """Estimation over a computation you could do exactly but should not.

    The point is to practise bounding rather than solving: at 15 minutes
    for the section there is no time for long multiplication, and the
    scoring does not reward it.
    """
    shape = rng.randint(0, 3)
    if shape == 0:
        a, b = rng.randint(210, 9800), rng.randint(210, 9800)
        return Item(
            "iv_product",
            f"{a} x {b}  [lower upper]",
            F(a * b),
            kind=INTERVAL,
            note="round both to one significant figure, then bracket",
        )
    if shape == 1:
        a, b = rng.randint(4000, 999_999), rng.randint(21, 97)
        return Item(
            "iv_quotient",
            f"{a} / {b}  [lower upper]",
            F(a, b),
            kind=INTERVAL,
            note="bracket the divisor, not the dividend",
        )
    if shape == 2:
        n = rng.randint(2, 12)
        base = rng.randint(3, 19)
        return Item(
            "iv_power",
            f"{base}^{n}  [lower upper]",
            F(base**n),
            kind=INTERVAL,
            note=f"log10 = {n} * log10({base})",
        )
    n = rng.randint(200, 99_000)
    root = F(round(n**0.5 * 10**6), 10**6)
    return Item(
        "iv_sqrt",
        f"square root of {n}  [lower upper]",
        root,
        kind=INTERVAL,
        note="find the two neighbouring perfect squares",
    )


INTERVAL_FAMILIES = (
    (fermi, 7),
    (arithmetic_estimate, 3),
)
