# First 4H Candle Breakout and Re-entry

### A strattest research study

We took a popular YouTube scalping strategy, turned it into exact rules, and tested it on 5-minute data across five currency pairs and gold, from 2016 to 2026.

**The verdict: it doesn't make money after trading costs.** The original strategy has no edge. Two rules found in the study make it clearly better, and they kept doing so on years they had never seen. But the stops are tight, costs eat a big share of every trade, and even the improved version loses about 0.07R a trade after costs. We're not taking it live.

The research is complete: five notebooks, from the strategy as presented to the final check on the vault.

## The strategy

This strategy was found by searching YouTube for "profitable forex strategy."

**Source:** [YouTube video](https://www.youtube.com/watch?v=O5eC5lY7ZXY)

The rules, as presented:

1. Mark the high and low of the first 4-hour candle of the day, using New York time.
2. On the 5-minute chart, wait for a candle to close outside that range. Wicks don't count.
3. Wait for a candle to close back inside the range.
4. A break above followed by a close back inside is a short. A break below followed by a close back inside is a long.
5. Place the stop at the extreme of the breakout move and target twice the risk (2R).
6. Take as many trades as the day offers.

## Data and how it is split

- **Markets:** EURUSD, GBPUSD, USDJPY, AUDUSD, NZDUSD, XAUUSD (gold)
- **Data:** 5-minute candles from MetaTrader 5 (IC Markets), converted to New York time
- **Gold** starts in January 2018, because the broker's gold data before that is too thin.

The data was split before any study work, so each check runs on years that were never used to choose rules:

| Period | Used for |
|---|---|
| 2016 to 2021 | Study: looking for conditions, and testing rules |
| 2022 to 2023 | Held back: the final rules, run once |
| 2024 to December 2026 | Vault: opened once, for the last check |

## Costs

Every result from notebook 3 onwards is after costs, measured from the broker rather than guessed:

- **Spread:** the typical spread for each market at each hour of the New York day, measured from the broker's tick data.
- **Commission:** 7 USD per lot for the round trip, from the account's own trade history.

In the original strategy, stops are often just 5 to 10 pips, so costs take about 0.15R to 0.26R from an average currency trade. The final rules skip many of the tightest stops, which brings the cost down to about 0.05R to 0.08R a trade. That's still enough to push them below zero, and it's the single biggest reason the strategy loses.

## Notebooks

### 1. Baseline: `notebooks/01_baseline.ipynb`

The strategy exactly as presented, 2016 to 2023, before costs.

- **24,055 trades, -261R in total**, about -0.01R per trade.
- Average result per trade ranged from -0.039R (AUDUSD) to +0.017R (USDJPY) across markets.
- About 37% of trades win. Roughly 1 in 4 reaches the target, more than half hit the stop, and about 1 in 5 is closed at the end of the day.
- 23 of 46 market-years were positive, which is what a coin flip would give.

**Verdict: no edge before costs.**

CHART: plots/equity_curve_r.png | Cumulative result in R

### 2. Study: `notebooks/02_study.ipynb`

Every setup from 2016 to 2021, grouped by conditions fixed in advance: the range (size and where price closed inside it), the breakout (which one of the day, how fast, how far, how long outside, how fast it came back) and the trend. Each group is compared with the average of all setups, per market and per year.

A condition only counts if it holds on most markets and in most years.

- **The strongest finding: skip small breakouts**, where price went less than a quarter of the range height outside before returning.
- The notebook ends with a closed list of ten rules and observations to test next, with nothing added or dropped after seeing more data.

### 3. Test: `notebooks/03_test.ipynb`

Each of the ten rules is tested alone, as a full strategy after costs, on 2016 to 2021. A rule has to beat that market's original strategy after costs, and do it in at least 4 of 6 years. The rules that pass are then combined one at a time, and a rule is kept only if it still helps.

**The final rules:** skip small breakouts, and skip mostly top days (32 or more of the range's 48 closes in its top half). They improve every market, but after costs all of them stay slightly below zero.

### 4. Final rules: `notebooks/04_final_rules.ipynb`

The strategy and the two rules are written once, in `strategy.py`. The same file can run the backtest and a live bot, so the two can be compared trade by trade. The notebook checks the file against notebook 3, sets a pass mark, then runs the held-back years 2022 and 2023 once.

**The pass mark**, written before looking: the final rules must beat the original strategy after costs, and must not be clearly losing.

| Market | Original strategy R | Final rules R | Result |
|---|---|---|---|
| EURUSD | -0.125 | -0.091 | pass |
| GBPUSD | -0.108 | -0.016 | pass |
| USDJPY | -0.103 | -0.133 | fail |
| AUDUSD | -0.111 | -0.058 | pass |
| NZDUSD | -0.082 | -0.064 | pass |
| XAUUSD | -0.098 | -0.082 | pass |

The rules still helped on 5 of 6 markets, but every market lost money after costs. All six together averaged -0.072R over 2,792 trades.

### 5. Vault: `notebooks/05_vault.ipynb`

The five markets that passed run once on the vault, January 2024 to December 2026, with the same pass mark.

| Market | Original strategy R | Final rules R | Result |
|---|---|---|---|
| EURUSD | -0.165 | -0.062 | pass |
| GBPUSD | -0.130 | -0.066 | pass |
| AUDUSD | -0.164 | -0.091 | fail |
| NZDUSD | -0.244 | -0.142 | fail |
| XAUUSD | -0.063 | +0.008 | pass |
| All five | -0.155 | -0.072 | |

The rules helped on every market. Over all eleven years, they beat the original strategy in 11 of 11 years on EURUSD and on all five markets together. But all five together still lost 0.072R a trade, well outside what luck could explain.

CHART: plots/equity_r_2016_2026.png | Equity curves in R, 2016 to 2026

In USD at one lot, gold dominates: one lot is always 100 ounces, and at today's gold price a single bad year, 2026, wiped out everything before it.

CHART: plots/equity_usd_2016_2026.png | Equity curves in USD, 2016 to 2026

## Conclusion

- **The original strategy has no edge.** Around zero before costs, clearly losing after.
- **Two simple rules make it better**, and that held on the study years, the held-back years and the vault.
- **Costs win.** With stops this tight, spread and commission take too much of every trade. Even the improved strategy loses about 0.07R a trade after costs on years it had never seen.
- **We're not taking it live.** A live run would only confirm a loss we've already measured.

What's left behind: a strategy file that a backtest and a live bot can share, two rules that held up on eleven years of data, and an honest answer about a popular strategy.

## How it was tested

Where the video was unclear, we made each rule precise before running any test:

- The reference candle is 00:00 to 04:00 New York time. Setups run until midnight, when any open trade is closed. Fridays end at 17:00.
- Trades enter at the open of the candle after the re-entry.
- On very large breakouts, the creator moves the stop to a nearby level by eye. We made this a fixed rule: if the stop is more than 2 range heights from the entry, it moves to the nearest swing point confirmed before entry.
- If one candle touches both the stop and the target, the trade counts as a loss.
- One trade is open at a time.
- Results are in R, where 1R is the amount risked on a trade. USD is shown at one lot per trade.
- Every pass mark was written down before the result it judged.

## Repository contents

```
├── data/
│   ├── cooked/              # daily, setups and trades tables
│   ├── costs/               # measured spreads per market and hour
│   ├── holdout/             # vault data, 2024 onward (not in the repo)
│   └── raw/                 # 5-minute data per market (not in the repo)
├── notebooks/
│   ├── 01_baseline.ipynb    # data, rules and the strategy as presented
│   ├── 02_study.ipynb       # which conditions separate good setups from bad
│   ├── 03_test.ipynb        # each rule tested after costs, then combined
│   ├── 04_final_rules.ipynb # the strategy file, checked, then the held-back years
│   └── 05_vault.ipynb       # the vault, and every year side by side
├── plots/                   # charts
├── README.md
├── requirements.txt
└── strategy.py              # the whole strategy, shared by the backtest and a live bot
```

## How to reproduce

1. Install the requirements:
```
pip install -r requirements.txt
```
2. Raw 5-minute data is not included. `01_baseline.ipynb` fetches it from the MetaTrader 5 terminal, which runs on Windows and needs a broker account. Broker symbol names and server times vary, so check both before fetching.
3. Run the notebooks in order, 01 to 05. The tables in `data/cooked/` and the spreads in `data/costs/` are included, so you can read them without fetching anything.

## About strattest

strattest takes trading ideas, turns them into clear rules, and tests them against years of historical data, so traders can see how they actually behave.

Have a strategy you'd like tested? Visit [strattest.app](https://strattest.app).

---

*This research is for educational purposes only and is not financial advice. Past results do not guarantee future performance.*