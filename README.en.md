# BaseballStatsKit

A zero-dependency Python 3 baseball statistics toolkit: batting, pitching and fielding metrics in one file, with correct parsing of the innings-pitched `.1` / `.2` notation (`6.1` = 6 innings and 1 out, `6.2` = 6 innings and 2 outs — never the decimal 6.1).

[简体中文](README.md) · [繁體中文](README.zh-TW.md)

## Features

- **Innings notation**: `parse_innings`, `innings_to_outs`, `outs_to_innings_notation`, `add_innings`; invalid suffixes such as `6.3` raise immediately.
- **Batting**: AVG, OBP, SLG, OPS, ISO, BABIP and total bases, plus a one-call `batting_line`.
- **Pitching**: ERA, WHIP, K/9, BB/9, H/9, HR/9, K/BB and FIP, plus a one-call `pitching_line`; ERA accepts a custom game length (7 for softball).
- **Fielding & more**: fielding percentage, range factor per 9 innings, stolen-base percentage, win percentage.
- **Formatting**: baseball house style — `.300`, `3.46`.
- **Validation**: negatives, fractional counting stats, more hits than at-bats and zero denominators raise `ValueError` instead of returning made-up numbers.
- **Zero dependencies**: standard library only, single module `baseballstatskit.py`, built-in CLI.

## Installation

Nothing to install — Python 3.8+ is enough. Drop `baseballstatskit.py` into your project and import it, or clone the repository and run from its root.

## Usage

```python
import baseballstatskit as bs

bs.parse_innings("6.1")            # 6.3333... (6 innings, 1 out)
bs.add_innings("6.2", "0.2")       # '7.1'
bs.batting_average(30, 100)        # 0.3
line = bs.batting_line(at_bats=100, hits=30, doubles=8, home_runs=6,
                       walks=12, hit_by_pitch=2, sacrifice_flies=1,
                       strikeouts=20)
print(bs.format_rate(line["ops"])) # .935
bs.era(2, "6.1")                   # 2.8421...
bs.whip(walks=2, hits=5, innings="6.1")
bs.fielding_percentage(90, 8, 2)   # 0.98
```

## API

| Function | Description |
|---|---|
| `parse_innings(v)` / `innings_to_outs(v)` | notation → true innings / outs |
| `outs_to_innings_notation(outs)` / `format_innings(v)` / `add_innings(*v)` | outs → notation, normalise, add innings |
| `total_bases(1B, 2B, 3B, HR)` | total bases |
| `batting_average(h, ab)` | batting average |
| `on_base_percentage(h, bb, hbp, ab, sf=0)` | on-base percentage |
| `slugging_percentage(tb, ab)` / `ops(obp, slg)` / `isolated_power(slg, avg)` | SLG / OPS / ISO |
| `babip(h, hr, ab, k, sf=0)` | batting average on balls in play |
| `batting_line(ab, h, ...)` | full slash-line dict (avg/obp/slg/ops/iso/total_bases/singles/babip) |
| `era(er, ip, game_innings=9)` | earned run average |
| `whip(bb, h, ip)` | walks plus hits per inning |
| `strikeouts_per_9` / `walks_per_9` / `hits_per_9` / `home_runs_per_9` | per-9 rates |
| `k_bb_ratio(k, bb)` / `fip(hr, bb, hbp, k, ip, constant=3.10)` | K/BB, FIP |
| `pitching_line(ip, ...)` | full pitching-line dict |
| `fielding_percentage(po, a, e)` / `range_factor(po, a, ip)` | FPCT / RF per 9 |
| `stolen_base_percentage(sb, cs)` / `win_percentage(w, l)` | SB% / win% |
| `format_rate(v)` / `format_era(v)` | `.300` / `3.46` formatting |

Every pitching/fielding `ip` argument accepts baseball-notation strings such as `"6.1"` or plain numbers.

## CLI

```bash
python3 baseballstatskit.py batting --ab 100 --h 30 --doubles 8 --hr 6 --bb 12
python3 baseballstatskit.py pitching --ip 6.1 --er 2 --h 5 --bb 2 --k 8
python3 baseballstatskit.py fielding --po 90 --a 8 --e 2 --ip 81.0
python3 baseballstatskit.py innings 6.2 0.2
python3 baseballstatskit.py batting --ab 100 --h 30 --json
```

Every subcommand supports `--json`; invalid input exits with code 2 and an explanation on stderr.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

37 unittests covering innings notation, batting/pitching/fielding formulas, validation edges and the CLI.

## License

MIT — see [LICENSE](LICENSE).
