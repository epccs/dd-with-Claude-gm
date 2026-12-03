#!/usr/bin/env python3
"""Dice roller for the campaign.

Uses the `secrets` module (OS-level randomness), never `random`.
Prints every die rolled and the total.

Examples
--------
    python tools/dice.py 2d6+3
    python tools/dice.py 1d20+5 --adv
    python tools/dice.py "1d20+5 dis"
    python tools/dice.py 1d20+5 adv, 2d6+3          # several rolls, comma-separated
    python tools/dice.py 1d8+2d6-1 -l "Ek smite"     # label the roll
    python tools/dice.py 4d6kh3 -n 6                 # ability scores: 4d6 keep highest 3, six times
    python tools/dice.py d%                          # percentile (d100)

Syntax
------
    NdM        roll N dice with M sides (N defaults to 1; d% = d100)
    NdMkhK     keep the highest K       NdMklK   keep the lowest K
    +X / -X    flat modifiers; terms can be chained: 1d8+1d6+3
    adv / dis  (word inside the expression, or --adv / --dis flag)
               rolls the first single d20 twice and keeps the higher/lower.
               Advantage and disadvantage together cancel out (5e rule).
"""
from __future__ import annotations

import argparse
import re
import secrets
import sys

TERM_RE = re.compile(r"([+-]?)(?:(\d*)d(\d+|%)(?:(kh|kl)(\d+))?|(\d+))")
MAX_DICE = 1000
MAX_SIDES = 10000


def roll_die(sides: int) -> int:
    return secrets.randbelow(sides) + 1


def parse(expr: str) -> list[dict]:
    if re.search(r"[0-9%]\s+[0-9d]", expr, re.I):
        raise ValueError(f"missing + or - between terms in {expr!r} (use commas for separate rolls)")
    s = expr.replace(" ", "").lower()
    if not s:
        raise ValueError("empty expression")
    terms: list[dict] = []
    pos = 0
    while pos < len(s):
        m = TERM_RE.match(s, pos)
        if not m or m.end() == pos:
            raise ValueError(f"can't parse {expr!r} near {s[pos:]!r}")
        sign_txt, count, sides, keep_mode, keep_n, const = m.groups()
        if terms and not sign_txt:
            raise ValueError(f"missing + or - before {m.group(0)!r} in {expr!r}")
        sign = -1 if sign_txt == "-" else 1
        if const is not None:
            terms.append({"kind": "const", "sign": sign, "value": int(const)})
        else:
            n = int(count) if count else 1
            m_sides = 100 if sides == "%" else int(sides)
            if not 1 <= n <= MAX_DICE:
                raise ValueError(f"dice count must be 1..{MAX_DICE}")
            if not 1 <= m_sides <= MAX_SIDES:
                raise ValueError(f"die sides must be 1..{MAX_SIDES}")
            keep = None
            if keep_mode:
                k = int(keep_n)
                if not 1 <= k <= n:
                    raise ValueError(f"can't keep {k} of {n} dice")
                keep = (keep_mode, k)
            terms.append({"kind": "dice", "sign": sign, "count": n,
                          "sides": m_sides, "keep": keep})
        pos = m.end()
    return terms


def split_mode(expr: str) -> tuple[str, bool, bool]:
    """Pull 'adv'/'dis' words out of an expression."""
    adv = dis = False
    words = []
    for w in expr.split():
        lw = w.lower()
        if lw in ("adv", "advantage"):
            adv = True
        elif lw in ("dis", "disadvantage", "disadv"):
            dis = True
        else:
            words.append(w)
    return " ".join(words), adv, dis


def evaluate(expr: str, adv: bool, dis: bool, label: str | None) -> int:
    expr, a2, d2 = split_mode(expr)
    adv, dis = adv or a2, dis or d2
    terms = parse(expr)

    mode = None
    if adv and dis:
        mode_note = " (advantage + disadvantage cancel: rolling normally)"
    elif adv or dis:
        mode = "adv" if adv else "dis"
        mode_note = " with ADVANTAGE" if adv else " with DISADVANTAGE"
    else:
        mode_note = ""

    target = None
    if mode:
        for i, t in enumerate(terms):
            if t["kind"] == "dice" and t["sides"] == 20 and t["count"] == 1 and not t["keep"]:
                target = i
                break
        if target is None:
            raise ValueError("advantage/disadvantage needs a single d20 in the expression")

    header = f"{expr.replace(' ', '')}{mode_note}"
    print(f"[{label}] {header}" if label else header)

    total = 0
    natural = None
    for i, t in enumerate(terms):
        sign_txt = "-" if t["sign"] < 0 else "+"
        if t["kind"] == "const":
            total += t["sign"] * t["value"]
            print(f"  modifier: {sign_txt}{t['value']}")
            continue

        count, sides, keep = t["count"], t["sides"], t["keep"]
        if i == target:
            count, keep = 2, ("kh" if mode == "adv" else "kl", 1)
        rolls = [roll_die(sides) for _ in range(count)]
        name = f"{t['count']}d{sides}" + (f"{t['keep'][0]}{t['keep'][1]}" if t["keep"] else "")
        if i == target:
            name = f"d20 ({mode})"

        if keep:
            ordered = sorted(rolls, reverse=(keep[0] == "kh"))
            kept = ordered[: keep[1]]
            dropped = ordered[keep[1]:]
            value = sum(kept)
            detail = (f"{', '.join(map(str, rolls))} -> keep {', '.join(map(str, kept))}"
                      + (f" (drop {', '.join(map(str, dropped))})" if dropped and len(kept) > 1 else ""))
        else:
            kept = rolls
            value = sum(rolls)
            detail = ", ".join(map(str, rolls))
            if len(rolls) > 1:
                detail += f" (sum {value})"

        if sides == 20 and len(kept) == 1 and natural is None:
            natural = kept[0]

        prefix = "" if t["sign"] > 0 else "minus "
        print(f"  {prefix}{name}: {detail}")
        total += t["sign"] * value

    note = ""
    if natural == 20:
        note = "   << NATURAL 20 >>"
    elif natural == 1:
        note = "   << natural 1 >>"
    print(f"  = {total}{note}")
    return total


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Roll dice with secure randomness. Separate several rolls with commas.",
        epilog='e.g.  dice.py 1d20+5 --adv    dice.py "2d6+3, 1d4"    dice.py 4d6kh3 -n 6')
    p.add_argument("expression", nargs="+", help="dice expression(s), e.g. 2d6+3")
    p.add_argument("-a", "--adv", action="store_true", help="advantage on the d20")
    p.add_argument("-d", "--dis", action="store_true", help="disadvantage on the d20")
    p.add_argument("-l", "--label", help="label shown with the roll (e.g. 'Ek attack')")
    p.add_argument("-n", "--times", type=int, default=1, help="repeat each roll N times")
    args = p.parse_args(argv)

    if not 1 <= args.times <= 100:
        p.error("--times must be 1..100")

    exprs = [e.strip() for e in " ".join(args.expression).split(",") if e.strip()]
    try:
        for expr in exprs:
            for _ in range(args.times):
                evaluate(expr, args.adv, args.dis, args.label)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
