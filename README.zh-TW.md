# BaseballStatsKit

零相依 Python 3 棒球數據統計工具：打擊、投球、守備核心指標一次算完，並正確解析投球局數的 `.1` / `.2` 記法（`6.1` = 6 局 1 出局，`6.2` = 6 局 2 出局，絕不是小數 6.1）。

[简体中文](README.md) · [English](README.en.md)

## 功能

- **局數記法**：`parse_innings` / `innings_to_outs` / `outs_to_innings_notation` / `add_innings`，非法後綴（如 `6.3`）直接報錯。
- **打擊**：打擊率 AVG、上壘率 OBP、長打率 SLG、OPS、ISO、BABIP、總壘打數 TB，一次給出完整打擊線 `batting_line`。
- **投球**：ERA、WHIP、K/9、BB/9、H/9、HR/9、K/BB、FIP，一次給出完整投球線 `pitching_line`；ERA 可指定每場局數（壘球 7 局）。
- **守備與其他**：守備率 FPCT、範圍因子 RF/9、盜壘成功率、勝率。
- **格式化**：棒球慣例格式 `.300`、`3.46`。
- **驗證**：負數、非整數計數、安打多於打數、分母為零等都會拋 `ValueError`，不給假數據。
- **零相依**：僅用 Python 標準函式庫，單檔案 `baseballstatskit.py`，自帶 CLI。

## 安裝

無需安裝，Python 3.8+ 即可。把 `baseballstatskit.py` 放進專案目錄直接匯入，或複製儲存庫後在根目錄執行。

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

| 函式 | 說明 |
|---|---|
| `parse_innings(v)` / `innings_to_outs(v)` | 局數記法 → 真實局數 / 出局數 |
| `outs_to_innings_notation(outs)` / `format_innings(v)` / `add_innings(*v)` | 出局數 → 記法、正規化、局數相加 |
| `total_bases(1B, 2B, 3B, HR)` | 總壘打數 |
| `batting_average(h, ab)` | 打擊率 |
| `on_base_percentage(h, bb, hbp, ab, sf=0)` | 上壘率 |
| `slugging_percentage(tb, ab)` / `ops(obp, slg)` / `isolated_power(slg, avg)` | 長打率 / OPS / ISO |
| `babip(h, hr, ab, k, sf=0)` | 擊球進場安打率 |
| `batting_line(ab, h, ...)` | 完整打擊線字典（avg/obp/slg/ops/iso/total_bases/singles/babip） |
| `era(er, ip, game_innings=9)` | 自責分率 |
| `whip(bb, h, ip)` | 每局上壘人數 |
| `strikeouts_per_9` / `walks_per_9` / `hits_per_9` / `home_runs_per_9` | 每 9 局三振/保送/安打/全壘打 |
| `k_bb_ratio(k, bb)` / `fip(hr, bb, hbp, k, ip, constant=3.10)` | K/BB、FIP |
| `pitching_line(ip, ...)` | 完整投球線字典 |
| `fielding_percentage(po, a, e)` / `range_factor(po, a, ip)` | 守備率 / 範圍因子 |
| `stolen_base_percentage(sb, cs)` / `win_percentage(w, l)` | 盜壘成功率 / 勝率 |
| `format_rate(v)` / `format_era(v)` | `.300` / `3.46` 式格式化 |

所有投球/守備函式的 `ip` 都接受棒球記法字串（如 `"6.1"`）或數字。

## CLI

```bash
python3 baseballstatskit.py batting --ab 100 --h 30 --doubles 8 --hr 6 --bb 12
python3 baseballstatskit.py pitching --ip 6.1 --er 2 --h 5 --bb 2 --k 8
python3 baseballstatskit.py fielding --po 90 --a 8 --e 2 --ip 81.0
python3 baseballstatskit.py innings 6.2 0.2
python3 baseballstatskit.py batting --ab 100 --h 30 --json
```

每個子命令都支援 `--json` 輸出；參數不合法時結束碼為 2 並在 stderr 說明原因。

## 測試

```bash
python3 -m unittest discover -s tests -v
```

共 37 個 unittest，涵蓋局數記法、打擊/投球/守備公式、邊界驗證與 CLI。

## 授權

MIT，見 [LICENSE](LICENSE)。
