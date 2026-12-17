# First 4H Candle Breakout and Re-entry

### A strattest research study

We took a popular YouTube scalping strategy, turned it into exact rules, and tested it on 5-minute data across five currency pairs and gold. Traded as presented, the strategy shows no edge before costs. The study then looks at which conditions, known at the moment of entry, separate setups that work from setups that fail.

This is work in progress. Two of three notebooks are done.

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

The data is split before any study work, so the final test runs on years that were never used to choose rules:

| Period | Used for |
|---|---|
| 2016 to 2021 | Study: looking for conditions |
| 2022 to 2023 | Held back: testing the rules the study produced, unchanged |
| 2024 onward | Vault: opened once, for the final check |

## Notebooks

### 1. Baseline: `notebooks/01_baseline.ipynb`

The strategy exactly as presented, 2016 to 2023, before costs.

- **24,055 trades, -261R in total**, about -0.01R per trade.
- Average result per trade ranged from -0.039R (AUDUSD) to +0.017R (USDJPY) across markets.
- About 37% of trades win. Roughly 1 in 4 reaches the target, more than half hit the stop, and about 1 in 5 is closed at the end of the day.
- 23 of 46 market-years were positive, which is what a coin flip would give.

| Market | Total R |
|---|---|
| EURUSD | -121R |
| GBPUSD | +14R |
| USDJPY | +68R |
| AUDUSD | -177R |
| NZDUSD | -32R |
| XAUUSD | -13R |

**Verdict: no edge before costs.**

![Cumulative result in R](plots/equity_curve_r.png)

### 2. Study: `notebooks/02_study.ipynb`

Every setup from 2016 to 2021, not only the ones the baseline traded, grouped by conditions fixed in advance: session, first breakout of the day or later, range size compared with recent days, how far the breakout went, and trend. Each group is compared with the average of all setups, in R and in USD at a fixed position size, per market and per year.

A condition only counts if it holds on most markets and in most years, not on the totals alone.

- **The strongest finding: skip small breakouts** (price went less than a quarter of the range height outside before returning). It improved results on 5 to 6 of 6 markets and in 5 to 6 of 6 years, by about 0.04R per setup.
- Other conditions (only first breakouts, only medium breakouts, only fast returns) pointed the same way but were weaker and less consistent.
- The notebook ends with a fixed list of rules and observations to test next. The list is closed: nothing gets added or dropped after seeing more data.

![Cumulative P&L in dollars](plots/equity_curve_usd.png)

### 3. Test: coming next

Each rule from the study is tested alone, after trading costs, then in combination. The final set runs once on the held-back years 2022 to 2023. If it holds up, the rules go to a live bot, and every live trade is published next to its backtest so the two can be compared.

## How it was tested

Where the video was unclear, we made each rule precise before running any test. The main decisions:

- The reference candle is 00:00 to 04:00 New York time. Setups run until midnight, when any open trade is closed. Fridays end at 17:00.
- Trades enter at the open of the candle after the re-entry.
- On very large breakouts, the creator moves the stop to a nearby level by eye. We made this a fixed rule: if the stop distance is more than 2 times the range height, the stop moves to the nearest swing point confirmed before entry.
- If one candle touches both the stop and the target, the trade counts as a loss.
- One trade is open at a time.
- All results are in R, where 1R is the amount risked on a trade, and are shown before trading costs unless stated.

## Repository contents

```
├── notebooks/
│   ├── 01_baseline.ipynb    # data, rules and the strategy as presented
│   └── 02_study.ipynb       # which conditions separate good setups from bad
├── data/
│   ├── raw/                 # 5-minute data per market (not in the repo)
│   ├── holdout/             # vault data, 2024 onward (not in the repo)
│   └── cooked/             # daily, setups and trades tables per market
└── plots/                   # charts
```

## How to reproduce

1. Install the requirements:
```
pip install -r requirements.txt
```
2. Raw 5-minute data is not included. `01_baseline.ipynb` fetches it from the MetaTrader 5 terminal, which runs on Windows and needs a broker account. Broker symbol names and server times vary, so check both before fetching.
3. Run `01_baseline.ipynb`, then `02_study.ipynb`. The results tables in `data/cooked/` are included, so you can read them without fetching anything.

## About strattest

strattest takes trading ideas, turns them into clear rules, and tests them against years of historical data, so traders can see how they actually behave.

Have a strategy you'd like tested? Visit [strattest.app](https://strattest.app).

---

*This research is for educational purposes only and is not financial advice. Past results do not guarantee future performance.*