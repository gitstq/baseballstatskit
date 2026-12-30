import io
import json
import math
import unittest
from contextlib import redirect_stderr, redirect_stdout

import baseballstatskit as bs


class TestInnings(unittest.TestCase):
    def test_whole_innings(self):
        self.assertEqual(bs.innings_to_outs("6"), 18)
        self.assertEqual(bs.innings_to_outs(6), 18)
        self.assertEqual(bs.parse_innings("6.0"), 6.0)

    def test_one_out_notation(self):
        self.assertEqual(bs.innings_to_outs("6.1"), 19)
        self.assertAlmostEqual(bs.parse_innings("6.1"), 6 + 1 / 3)

    def test_two_out_notation(self):
        self.assertEqual(bs.innings_to_outs("6.2"), 20)
        self.assertAlmostEqual(bs.parse_innings("6.2"), 6 + 2 / 3)

    def test_float_input(self):
        self.assertEqual(bs.innings_to_outs(6.1), 19)
        self.assertEqual(bs.innings_to_outs(0.2), 2)

    def test_invalid_fraction_rejected(self):
        for bad in ("6.3", "6.9", "6.10", "-1.1", "abc", "", "6."):
            with self.assertRaises(ValueError, msg=bad):
                bs.innings_to_outs(bad)

    def test_negative_and_bool_rejected(self):
        with self.assertRaises(ValueError):
            bs.innings_to_outs(-1)
        with self.assertRaises(TypeError):
            bs.innings_to_outs(True)

    def test_outs_round_trip(self):
        for outs in range(0, 40):
            self.assertEqual(
                bs.innings_to_outs(bs.outs_to_innings_notation(outs)), outs)
        self.assertEqual(bs.outs_to_innings_notation(19), "6.1")
        self.assertEqual(bs.format_innings("6"), "6.0")

    def test_add_innings_carries_outs(self):
        self.assertEqual(bs.add_innings("6.2", "0.2"), "7.1")
        self.assertEqual(bs.add_innings("1.1", "1.1", "1.1"), "4.0")
        with self.assertRaises(ValueError):
            bs.add_innings()


class TestBatting(unittest.TestCase):
    def test_total_bases(self):
        self.assertEqual(bs.total_bases(10, 5, 2, 3), 10 + 10 + 6 + 12)
        self.assertEqual(bs.total_bases(), 0)

    def test_batting_average(self):
        self.assertAlmostEqual(bs.batting_average(30, 100), 0.300)
        self.assertEqual(bs.batting_average(0, 10), 0.0)

    def test_average_validation(self):
        with self.assertRaises(ValueError):
            bs.batting_average(5, 4)          # more hits than at-bats
        with self.assertRaises(ValueError):
            bs.batting_average(0, 0)          # no at-bats
        with self.assertRaises(ValueError):
            bs.batting_average(-1, 10)

    def test_on_base_percentage(self):
        # (30 H + 10 BB + 2 HBP) / (100 AB + 10 + 2 + 3 SF) = 42/115
        self.assertAlmostEqual(bs.on_base_percentage(30, 10, 2, 100, 3), 42 / 115)

    def test_slugging_and_ops(self):
        self.assertAlmostEqual(bs.slugging_percentage(50, 100), 0.500)
        self.assertAlmostEqual(bs.ops(0.400, 0.500), 0.900)
        self.assertAlmostEqual(bs.isolated_power(0.500, 0.300), 0.200)

    def test_babip(self):
        # (30-5) / (100-20-5+2) = 25/77
        self.assertAlmostEqual(bs.babip(30, 5, 100, 20, 2), 25 / 77)
        with self.assertRaises(ValueError):
            bs.babip(3, 5, 100, 20)

    def test_batting_line(self):
        line = bs.batting_line(at_bats=100, hits=30, doubles=8, triples=1,
                               home_runs=6, walks=12, hit_by_pitch=2,
                               sacrifice_flies=1, strikeouts=20)
        self.assertEqual(line["singles"], 15)
        self.assertEqual(line["total_bases"], 15 + 16 + 3 + 24)
        self.assertAlmostEqual(line["avg"], 0.300)
        self.assertAlmostEqual(line["slg"], 0.580)
        self.assertAlmostEqual(line["ops"], line["obp"] + line["slg"])

    def test_batting_line_rejects_impossible_hits(self):
        with self.assertRaises(ValueError):
            bs.batting_line(at_bats=100, hits=10, doubles=8, home_runs=5)

    def test_fractional_counts_rejected(self):
        with self.assertRaises(ValueError):
            bs.batting_average(2.5, 10)


class TestPitching(unittest.TestCase):
    def test_era(self):
        self.assertAlmostEqual(bs.era(3, "9.0"), 3.00)
        self.assertAlmostEqual(bs.era(2, "6.0"), 3.00)

    def test_era_uses_true_innings(self):
        # 1 ER over 6.1 IP (=6 1/3) -> 9 / 6.333... = 1.421...
        self.assertAlmostEqual(bs.era(1, "6.1"), 9 / (19 / 3))

    def test_era_short_game(self):
        self.assertAlmostEqual(bs.era(2, "7.0", game_innings=7), 2.00)

    def test_whip(self):
        self.assertAlmostEqual(bs.whip(3, 6, "9.0"), 1.00)
        self.assertAlmostEqual(bs.whip(1, 2, "3.0"), 1.00)

    def test_per_nine_rates(self):
        self.assertAlmostEqual(bs.strikeouts_per_9(9, "9.0"), 9.0)
        self.assertAlmostEqual(bs.walks_per_9(3, "6.0"), 4.5)
        self.assertAlmostEqual(bs.hits_per_9(8, "8.0"), 9.0)
        self.assertAlmostEqual(bs.home_runs_per_9(2, "18.0"), 1.0)

    def test_k_bb_ratio(self):
        self.assertAlmostEqual(bs.k_bb_ratio(30, 10), 3.0)
        with self.assertRaises(ValueError):
            bs.k_bb_ratio(30, 0)

    def test_fip(self):
        # (13*10 + 3*(30+5) - 2*150) / 180 + 3.10 = (-65)/180 + 3.10
        self.assertAlmostEqual(
            bs.fip(10, 30, 5, 150, "180.0"), -65 / 180 + 3.10)

    def test_zero_innings_rejected(self):
        for fn in (lambda: bs.era(1, "0.0"), lambda: bs.whip(1, 1, 0)):
            with self.assertRaises(ValueError):
                fn()

    def test_pitching_line(self):
        line = bs.pitching_line("6.2", earned_runs=2, hits=5, walks=2,
                                strikeouts=8, home_runs=1)
        self.assertAlmostEqual(line["innings"], 6 + 2 / 3)
        self.assertAlmostEqual(line["era"], 2 * 9 / (20 / 3))
        self.assertAlmostEqual(line["whip"], 7 / (20 / 3))
        self.assertAlmostEqual(line["k_bb_ratio"], 4.0)

    def test_pitching_line_no_walks(self):
        line = bs.pitching_line("9.0", strikeouts=10, walks=0)
        self.assertTrue(math.isinf(line["k_bb_ratio"]))


class TestFieldingAndFormatting(unittest.TestCase):
    def test_fielding_percentage(self):
        self.assertAlmostEqual(bs.fielding_percentage(90, 8, 2), 0.98)
        with self.assertRaises(ValueError):
            bs.fielding_percentage(0, 0, 0)

    def test_range_factor(self):
        self.assertAlmostEqual(bs.range_factor(20, 16, "81.0"), 4.0)

    def test_stolen_base_and_win_percentage(self):
        self.assertAlmostEqual(bs.stolen_base_percentage(30, 10), 0.75)
        self.assertAlmostEqual(bs.win_percentage(90, 72), 90 / 162)

    def test_format_rate(self):
        self.assertEqual(bs.format_rate(0.3), ".300")
        self.assertEqual(bs.format_rate(1.052), "1.052")
        self.assertEqual(bs.format_rate(0), ".000")

    def test_format_era(self):
        self.assertEqual(bs.format_era(3.456), "3.46")
        self.assertEqual(bs.format_era(0), "0.00")


class TestCli(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = bs.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_cli_batting_json(self):
        code, out, _ = self.run_cli(
            ["batting", "--ab", "100", "--h", "30", "--hr", "6", "--json"])
        self.assertEqual(code, 0)
        self.assertAlmostEqual(json.loads(out)["avg"], 0.3)

    def test_cli_pitching_text(self):
        code, out, _ = self.run_cli(
            ["pitching", "--ip", "6.1", "--er", "2", "--k", "8"])
        self.assertEqual(code, 0)
        self.assertIn("era", out)

    def test_cli_fielding(self):
        code, out, _ = self.run_cli(
            ["fielding", "--po", "90", "--a", "8", "--e", "2", "--json"])
        self.assertEqual(code, 0)
        self.assertAlmostEqual(
            json.loads(out)["fielding_percentage"], 0.98)

    def test_cli_innings_add(self):
        code, out, _ = self.run_cli(["innings", "6.2", "0.2"])
        self.assertEqual(code, 0)
        self.assertIn("7.1", out)

    def test_cli_invalid_innings_exit_code(self):
        code, _, err = self.run_cli(["innings", "6.3"])
        self.assertEqual(code, 2)
        self.assertIn("error", err)


if __name__ == "__main__":
    unittest.main()
