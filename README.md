# BaseballStatsKit

零依赖 Python 3 棒球数据统计工具：打击、投球、守备核心指标一算到底，并正确解析投球局数的 `.1` / `.2` 记法（`6.1` = 6 局 1 出局，`6.2` = 6 局 2 出局，绝不是小数 6.1）。

[English](README.en.md) · [繁體中文](README.zh-TW.md)

## 功能

- **局数记法**：`parse_innings` / `innings_to_outs` / `outs_to_innings_notation` / `add_innings`，非法后缀（如 `6.3`）直接报错。
- **打击**：打击率 AVG、上垒率 OBP、长打率 SLG、OPS、ISO、BABIP、总垒打数 TB，一次给出完整打击线 `batting_line`。
- **投球**：ERA、WHIP、K/9、BB/9、H/9、HR/9、K/BB、FIP，一次给出完整投球线 `pitching_line`；ERA 可指定每场局数（垒球 7 局）。
- **守备与其他**：守备率 FPCT、范围因子 RF/9、盗垒成功率、胜率。
- **格式化**：棒球惯例格式 `.300`、`3.46`。
- **校验**：负数、非整数计数、安打多于打数、分母为零等都会抛 `ValueError`，不给假数据。
- **零依赖**：仅用 Python 标准库，单文件 `baseballstatskit.py`，自带 CLI。

## 安装

无需安装，Python 3.8+ 即可。把 `baseballstatskit.py` 放进项目目录直接导入，或克隆仓库后在根目录运行。

## 用法

```python
import baseballstatskit as bs

bs.parse_innings("6.1")            # 6.3333...（6 局 1 出局）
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

| 函数 | 说明 |
|---|---|
| `parse_innings(v)` / `innings_to_outs(v)` | 局数记法 → 真实局数 / 出局数 |
| `outs_to_innings_notation(outs)` / `format_innings(v)` / `add_innings(*v)` | 出局数 → 记法、规范化、局数相加 |
| `total_bases(1B, 2B, 3B, HR)` | 总垒打数 |
| `batting_average(h, ab)` | 打击率 |
| `on_base_percentage(h, bb, hbp, ab, sf=0)` | 上垒率 |
| `slugging_percentage(tb, ab)` / `ops(obp, slg)` / `isolated_power(slg, avg)` | 长打率 / OPS / ISO |
| `babip(h, hr, ab, k, sf=0)` | 击球入场安打率 |
| `batting_line(ab, h, ...)` | 完整打击线字典（avg/obp/slg/ops/iso/total_bases/singles/babip） |
| `era(er, ip, game_innings=9)` | 自责分率 |
| `whip(bb, h, ip)` | 每局上垒人数 |
| `strikeouts_per_9` / `walks_per_9` / `hits_per_9` / `home_runs_per_9` | 每 9 局三振/保送/安打/全垒打 |
| `k_bb_ratio(k, bb)` / `fip(hr, bb, hbp, k, ip, constant=3.10)` | K/BB、FIP |
| `pitching_line(ip, ...)` | 完整投球线字典 |
| `fielding_percentage(po, a, e)` / `range_factor(po, a, ip)` | 守备率 / 范围因子 |
| `stolen_base_percentage(sb, cs)` / `win_percentage(w, l)` | 盗垒成功率 / 胜率 |
| `format_rate(v)` / `format_era(v)` | `.300` / `3.46` 式格式化 |

所有投球/守备函数的 `ip` 都接受棒球记法字符串（如 `"6.1"`）或数字。

## CLI

```bash
python3 baseballstatskit.py batting --ab 100 --h 30 --doubles 8 --hr 6 --bb 12
python3 baseballstatskit.py pitching --ip 6.1 --er 2 --h 5 --bb 2 --k 8
python3 baseballstatskit.py fielding --po 90 --a 8 --e 2 --ip 81.0
python3 baseballstatskit.py innings 6.2 0.2
python3 baseballstatskit.py batting --ab 100 --h 30 --json
```

每个子命令都支持 `--json` 输出；参数不合法时退出码为 2 并在 stderr 说明原因。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

共 37 个 unittest，覆盖局数记法、打击/投球/守备公式、边界校验与 CLI。

## 许可证

MIT，见 [LICENSE](LICENSE)。
