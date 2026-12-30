"""BaseballStatsKit — zero-dependency baseball statistics toolkit.

Computes classic batting, pitching and fielding metrics and parses the
baseball innings-pitched notation where ``6.1`` means 6 innings plus one
out (one third of an inning) and ``6.2`` means 6 innings plus two outs —
never the decimal fractions 6.1 / 6.2.

Standard library only. Python 3.8+.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from typing import Dict, Union

__version__ = "1.0.0"
__all__ = [
    "parse_innings", "innings_to_outs", "outs_to_innings_notation",
    "format_innings", "add_innings",
    "total_bases", "batting_average", "on_base_percentage",
    "slugging_percentage", "ops", "isolated_power", "babip", "batting_line",
    "era", "whip", "strikeouts_per_9", "walks_per_9", "hits_per_9",
    "home_runs_per_9", "k_bb_ratio", "fip", "pitching_line",
    "fielding_percentage", "range_factor", "stolen_base_percentage",
    "win_percentage", "format_rate", "format_era", "main",
]

Number = Union[int, float, str]


# ---------------------------------------------------------------------------
# validation helpers
# ---------------------------------------------------------------------------

def _non_negative(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number, got {type(value).__name__}")
    if math.isnan(value) or math.isinf(value):
        raise ValueError(f"{name} must be finite")
    if value < 0:
        raise ValueError(f"{name} must not be negative, got {value}")
    return float(value)


def _count(name: str, value: float) -> float:
    """A counting stat: non-negative and integral."""
    v = _non_negative(name, value)
    if v != int(v):
        raise ValueError(f"{name} must be a whole number, got {value}")
    return v


def _ratio(numerator: float, denominator: float, what: str) -> float:
    if denominator == 0:
        raise ValueError(f"cannot compute {what}: denominator is zero")
    return numerator / denominator


# ---------------------------------------------------------------------------
# innings-pitched notation (.1 = one out, .2 = two outs)
# ---------------------------------------------------------------------------

_INNINGS_RE = re.compile(r"^(\d+)(?:\.([0-2]))?$")


def innings_to_outs(value: Number) -> int:
    """Convert innings-pitched notation to a count of outs.

    Accepts ``"6"``, ``"6.0"``, ``"6.1"``, ``"6.2"`` (or the equivalent
    numbers ``6``, ``6.1``, ``6.2``).  ``6.1`` is 19 outs, ``6.2`` is 20.
    A fractional part other than .0/.1/.2 is invalid baseball notation and
    raises :class:`ValueError`.
    """
    if isinstance(value, bool):
        raise TypeError("innings must be a number or string, got bool")
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            raise ValueError("innings must be finite")
        if value < 0:
            raise ValueError(f"innings must not be negative, got {value}")
        # repr keeps 6.1 as '6.1' instead of 6.099999...
        text = repr(value)
    elif isinstance(value, int):
        if value < 0:
            raise ValueError(f"innings must not be negative, got {value}")
        text = str(value)
    elif isinstance(value, str):
        text = value.strip()
    else:
        raise TypeError(
            f"innings must be a number or string, got {type(value).__name__}")
    m = _INNINGS_RE.match(text)
    if not m:
        raise ValueError(
            f"invalid innings notation {value!r}: use whole innings with an "
            "optional .0/.1/.2 suffix for outs (e.g. '6.1' = 6 innings, 1 out)")
    whole = int(m.group(1))
    outs = int(m.group(2)) if m.group(2) else 0
    return whole * 3 + outs


def parse_innings(value: Number) -> float:
    """Return true innings as a float: ``parse_innings('6.1') == 6 + 1/3``."""
    return innings_to_outs(value) / 3.0


def outs_to_innings_notation(outs: int) -> str:
    """Inverse of :func:`innings_to_outs`: 19 outs -> ``'6.1'``."""
    o = int(_count("outs", outs))
    return f"{o // 3}.{o % 3}"


def format_innings(value: Number) -> str:
    """Normalise any accepted innings value to canonical ``'W.O'`` text."""
    return outs_to_innings_notation(innings_to_outs(value))


def add_innings(*values: Number) -> str:
    """Add innings in baseball notation: ``add_innings('6.2', '0.2') == '7.1'``."""
    if not values:
        raise ValueError("add_innings needs at least one value")
    return outs_to_innings_notation(sum(innings_to_outs(v) for v in values))


# ---------------------------------------------------------------------------
# batting
# ---------------------------------------------------------------------------

def total_bases(singles: float = 0, doubles: float = 0,
                triples: float = 0, home_runs: float = 0) -> int:
    """Total bases from hit breakdown: 1B + 2*2B + 3*3B + 4*HR."""
    return int(
        _count("singles", singles)
        + 2 * _count("doubles", doubles)
        + 3 * _count("triples", triples)
        + 4 * _count("home_runs", home_runs)
    )


def batting_average(hits: float, at_bats: float) -> float:
    """AVG = H / AB."""
    h, ab = _count("hits", hits), _count("at_bats", at_bats)
    if h > ab:
        raise ValueError("hits cannot exceed at_bats")
    return _ratio(h, ab, "batting average")


def on_base_percentage(hits: float, walks: float, hit_by_pitch: float,
                       at_bats: float, sacrifice_flies: float = 0) -> float:
    """OBP = (H + BB + HBP) / (AB + BB + HBP + SF)."""
    h = _count("hits", hits)
    bb = _count("walks", walks)
    hbp = _count("hit_by_pitch", hit_by_pitch)
    ab = _count("at_bats", at_bats)
    sf = _count("sacrifice_flies", sacrifice_flies)
    if h > ab:
        raise ValueError("hits cannot exceed at_bats")
    return _ratio(h + bb + hbp, ab + bb + hbp + sf, "on-base percentage")


def slugging_percentage(bases: float, at_bats: float) -> float:
    """SLG = TB / AB.  Use :func:`total_bases` to derive TB from hits."""
    tb, ab = _count("total_bases", bases), _count("at_bats", at_bats)
    return _ratio(tb, ab, "slugging percentage")


def ops(obp: float, slg: float) -> float:
    """OPS = OBP + SLG."""
    return _non_negative("obp", obp) + _non_negative("slg", slg)


def isolated_power(slg: float, avg: float) -> float:
    """ISO = SLG - AVG, a measure of raw extra-base power."""
    return _non_negative("slg", slg) - _non_negative("avg", avg)


def babip(hits: float, home_runs: float, at_bats: float,
          strikeouts: float, sacrifice_flies: float = 0) -> float:
    """BABIP = (H - HR) / (AB - K - HR + SF)."""
    h = _count("hits", hits)
    hr = _count("home_runs", home_runs)
    ab = _count("at_bats", at_bats)
    k = _count("strikeouts", strikeouts)
    sf = _count("sacrifice_flies", sacrifice_flies)
    if hr > h:
        raise ValueError("home_runs cannot exceed hits")
    return _ratio(h - hr, ab - k - hr + sf, "BABIP")


def batting_line(at_bats: float, hits: float, doubles: float = 0,
                 triples: float = 0, home_runs: float = 0,
                 walks: float = 0, hit_by_pitch: float = 0,
                 sacrifice_flies: float = 0,
                 strikeouts: float = 0) -> Dict[str, float]:
    """Full slash line AVG/OBP/SLG/OPS plus TB, ISO and BABIP.

    Singles are derived as H - 2B - 3B - HR and must not be negative.
    """
    ab, h = _count("at_bats", at_bats), _count("hits", hits)
    d = _count("doubles", doubles)
    t = _count("triples", triples)
    hr = _count("home_runs", home_runs)
    singles = h - d - t - hr
    if singles < 0:
        raise ValueError("doubles + triples + home_runs cannot exceed hits")
    tb = total_bases(singles, d, t, hr)
    avg = batting_average(h, ab)
    obp = on_base_percentage(h, walks, hit_by_pitch, ab, sacrifice_flies)
    slg = slugging_percentage(tb, ab)
    line = {
        "avg": avg, "obp": obp, "slg": slg, "ops": ops(obp, slg),
        "iso": isolated_power(slg, avg), "total_bases": float(tb),
        "singles": float(singles),
    }
    try:
        line["babip"] = babip(h, hr, ab, strikeouts, sacrifice_flies)
    except ValueError:
        line["babip"] = float("nan")
    return line


# ---------------------------------------------------------------------------
# pitching
# ---------------------------------------------------------------------------

def _true_innings(innings: Number) -> float:
    ip = parse_innings(innings)
    if ip == 0:
        raise ValueError("innings pitched must be greater than zero")
    return ip


def era(earned_runs: float, innings: Number, game_innings: float = 9) -> float:
    """ERA = ER * 9 / IP (use ``game_innings=7`` for softball/short games)."""
    er = _count("earned_runs", earned_runs)
    gi = _non_negative("game_innings", game_innings)
    if gi == 0:
        raise ValueError("game_innings must be greater than zero")
    return er * gi / _true_innings(innings)


def whip(walks: float, hits: float, innings: Number) -> float:
    """WHIP = (BB + H) / IP."""
    return (_count("walks", walks) + _count("hits", hits)) / _true_innings(innings)


def _per_9(name: str, count: float, innings: Number) -> float:
    return _count(name, count) * 9.0 / _true_innings(innings)


def strikeouts_per_9(strikeouts: float, innings: Number) -> float:
    """K/9 = K * 9 / IP."""
    return _per_9("strikeouts", strikeouts, innings)


def walks_per_9(walks: float, innings: Number) -> float:
    """BB/9 = BB * 9 / IP."""
    return _per_9("walks", walks, innings)


def hits_per_9(hits: float, innings: Number) -> float:
    """H/9 = H * 9 / IP."""
    return _per_9("hits", hits, innings)


def home_runs_per_9(home_runs: float, innings: Number) -> float:
    """HR/9 = HR * 9 / IP."""
    return _per_9("home_runs", home_runs, innings)


def k_bb_ratio(strikeouts: float, walks: float) -> float:
    """K/BB = K / BB."""
    return _ratio(_count("strikeouts", strikeouts),
                  _count("walks", walks), "K/BB ratio")


def fip(home_runs: float, walks: float, hit_by_pitch: float,
        strikeouts: float, innings: Number,
        constant: float = 3.10) -> float:
    """FIP = (13*HR + 3*(BB+HBP) - 2*K) / IP + constant.

    The constant centres FIP on the league ERA scale and varies by season;
    3.10 is a common modern MLB approximation.
    """
    hr = _count("home_runs", home_runs)
    bb = _count("walks", walks)
    hbp = _count("hit_by_pitch", hit_by_pitch)
    k = _count("strikeouts", strikeouts)
    c = _non_negative("constant", constant)
    return (13 * hr + 3 * (bb + hbp) - 2 * k) / _true_innings(innings) + c


def pitching_line(innings: Number, earned_runs: float = 0, hits: float = 0,
                  walks: float = 0, strikeouts: float = 0,
                  home_runs: float = 0, hit_by_pitch: float = 0,
                  fip_constant: float = 3.10) -> Dict[str, float]:
    """ERA/WHIP/K9/BB9/H9/HR9/K-BB/FIP in one dict (innings in .1/.2 notation)."""
    line = {
        "innings": parse_innings(innings),
        "era": era(earned_runs, innings),
        "whip": whip(walks, hits, innings),
        "k_per_9": strikeouts_per_9(strikeouts, innings),
        "bb_per_9": walks_per_9(walks, innings),
        "h_per_9": hits_per_9(hits, innings),
        "hr_per_9": home_runs_per_9(home_runs, innings),
        "fip": fip(home_runs, walks, hit_by_pitch, strikeouts, innings,
                   fip_constant),
    }
    try:
        line["k_bb_ratio"] = k_bb_ratio(strikeouts, walks)
    except ValueError:
        line["k_bb_ratio"] = float("inf") if strikeouts else float("nan")
    return line


# ---------------------------------------------------------------------------
# fielding / baserunning / team
# ---------------------------------------------------------------------------

def fielding_percentage(putouts: float, assists: float,
                        errors: float) -> float:
    """FPCT = (PO + A) / (PO + A + E)."""
    po = _count("putouts", putouts)
    a = _count("assists", assists)
    e = _count("errors", errors)
    return _ratio(po + a, po + a + e, "fielding percentage")


def range_factor(putouts: float, assists: float, innings: Number) -> float:
    """RF/9 = (PO + A) * 9 / defensive innings."""
    po, a = _count("putouts", putouts), _count("assists", assists)
    return (po + a) * 9.0 / _true_innings(innings)


def stolen_base_percentage(stolen_bases: float, caught_stealing: float) -> float:
    """SB% = SB / (SB + CS)."""
    sb = _count("stolen_bases", stolen_bases)
    cs = _count("caught_stealing", caught_stealing)
    return _ratio(sb, sb + cs, "stolen base percentage")


def win_percentage(wins: float, losses: float) -> float:
    """Win% = W / (W + L)."""
    w, l = _count("wins", wins), _count("losses", losses)
    return _ratio(w, w + l, "win percentage")


# ---------------------------------------------------------------------------
# formatting (baseball house style: .300, 3.45)
# ---------------------------------------------------------------------------

def format_rate(value: float, digits: int = 3) -> str:
    """Format a rate stat baseball-style: 0.3 -> '.300', 1.052 -> '1.052'."""
    v = _non_negative("value", value)
    text = f"{v:.{digits}f}"
    if text.startswith("0."):
        text = text[1:]
    return text


def format_era(value: float) -> str:
    """Format ERA/WHIP-style numbers with two decimals: 3.456 -> '3.46'."""
    return f"{_non_negative('value', value):.2f}"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _print_line(title: str, line: Dict[str, float], as_json: bool) -> None:
    if as_json:
        print(json.dumps(line, ensure_ascii=False, indent=2))
        return
    print(title)
    for key, value in line.items():
        if key in ("total_bases", "singles"):
            shown = str(int(value))
        elif key in ("era", "whip", "k_per_9", "bb_per_9", "h_per_9",
                     "hr_per_9", "k_bb_ratio", "fip", "innings"):
            shown = format_era(value) if math.isfinite(value) else str(value)
        else:
            shown = format_rate(value) if math.isfinite(value) else str(value)
        print(f"  {key:<12} {shown}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="baseballstatskit",
        description="Baseball statistics: batting, pitching, fielding, "
                    "and innings-pitched (.1/.2) notation.")
    p.add_argument("--version", action="version",
                   version=f"BaseballStatsKit {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    b = sub.add_parser("batting", help="AVG/OBP/SLG/OPS slash line")
    b.add_argument("--ab", type=int, required=True, help="at-bats")
    b.add_argument("--h", type=int, required=True, help="hits")
    b.add_argument("--doubles", type=int, default=0)
    b.add_argument("--triples", type=int, default=0)
    b.add_argument("--hr", type=int, default=0, help="home runs")
    b.add_argument("--bb", type=int, default=0, help="walks")
    b.add_argument("--hbp", type=int, default=0, help="hit by pitch")
    b.add_argument("--sf", type=int, default=0, help="sacrifice flies")
    b.add_argument("--k", type=int, default=0, help="strikeouts (for BABIP)")
    b.add_argument("--json", action="store_true")

    pi = sub.add_parser("pitching", help="ERA/WHIP/K9/BB9/FIP line")
    pi.add_argument("--ip", required=True,
                    help="innings pitched in baseball notation, e.g. 6.1")
    pi.add_argument("--er", type=int, default=0, help="earned runs")
    pi.add_argument("--h", type=int, default=0, help="hits allowed")
    pi.add_argument("--bb", type=int, default=0, help="walks")
    pi.add_argument("--k", type=int, default=0, help="strikeouts")
    pi.add_argument("--hr", type=int, default=0, help="home runs allowed")
    pi.add_argument("--hbp", type=int, default=0, help="hit batters")
    pi.add_argument("--fip-constant", type=float, default=3.10)
    pi.add_argument("--json", action="store_true")

    f = sub.add_parser("fielding", help="fielding percentage / range factor")
    f.add_argument("--po", type=int, required=True, help="putouts")
    f.add_argument("--a", type=int, required=True, help="assists")
    f.add_argument("--e", type=int, required=True, help="errors")
    f.add_argument("--ip", default=None,
                   help="defensive innings (baseball notation) for RF/9")
    f.add_argument("--json", action="store_true")

    inn = sub.add_parser("innings", help="parse/add innings notation")
    inn.add_argument("values", nargs="+",
                     help="one value to parse, several to add, e.g. 6.2 0.2")
    inn.add_argument("--json", action="store_true")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "batting":
            line = batting_line(args.ab, args.h, args.doubles, args.triples,
                                args.hr, args.bb, args.hbp, args.sf, args.k)
            _print_line("Batting line", line, args.json)
        elif args.command == "pitching":
            line = pitching_line(args.ip, args.er, args.h, args.bb, args.k,
                                 args.hr, args.hbp, args.fip_constant)
            _print_line(f"Pitching line (IP {format_innings(args.ip)})",
                        line, args.json)
        elif args.command == "fielding":
            line = {"fielding_percentage":
                    fielding_percentage(args.po, args.a, args.e)}
            if args.ip is not None:
                line["range_factor"] = range_factor(args.po, args.a, args.ip)
            _print_line("Fielding line", line, args.json)
        elif args.command == "innings":
            if len(args.values) == 1:
                v = args.values[0]
                result = {"notation": format_innings(v),
                          "outs": innings_to_outs(v),
                          "true_innings": parse_innings(v)}
            else:
                total = add_innings(*args.values)
                result = {"notation": total,
                          "outs": innings_to_outs(total),
                          "true_innings": parse_innings(total)}
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                print(f"{result['notation']} innings = {result['outs']} outs "
                      f"= {result['true_innings']:.4f} true innings")
    except (ValueError, TypeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
