"""
First 4H candle breakout and re-entry: the final rules.

This file holds the whole strategy in one place, so the same code is used for
backtesting in the notebooks and, later, for trading live.

Main function: run_strategy(candles, symbol, start, end, spreads)
It takes a market's 5-minute candles (New York time) and returns every trade
between the start and end dates, with the result before costs, the cost, and
the result after costs.
"""

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

# the range: the first 4 hours of the New York day (00:00 to 04:00), 48 five-minute candles
range_start_hour = 0
range_end_hour = 4
range_candles_needed = (range_end_hour - range_start_hour) * 12

# on Fridays, trading stops at 17:00 New York time
friday_close_hour = 17

# the target is 2 times the risk
target_r = 2

# large breakout rule: if the stop would be more than 2 range heights from the entry,
# use the nearest swing point instead; a swing needs 2 candles on each side
large_breakout_multiple = 2
swing_candles = 2

# rule 1: skip small breakouts (less than 0.25 range heights beyond the edge)
small_breakout_line = 0.25

# rule 2: skip mostly top days (32 or more of the 48 range closes in the top half)
mostly_top_closes = 32

# pip size per market
pip_size = {"EURUSD": 0.0001, "GBPUSD": 0.0001, "USDJPY": 0.01, "AUDUSD": 0.0001, "NZDUSD": 0.0001, "XAUUSD": 0.01}

# units in one lot: 100,000 for currency pairs, 100 ounces for gold
lot_units = {"EURUSD": 100000, "GBPUSD": 100000, "USDJPY": 100000, "AUDUSD": 100000, "NZDUSD": 100000, "XAUUSD": 100}

# commission per lot for the round trip, in USD (from the account history)
commission_usd = 7.0


# ---------------------------------------------------------------------------
# Costs
# ---------------------------------------------------------------------------

def pip_value_usd(symbol, price):
    """Value of one pip for one lot, in USD."""
    if symbol == "USDJPY":
        # one pip on one lot is 1,000 yen, turned into USD at the price
        return 1000 / price
    if symbol == "XAUUSD":
        # one pip (0.01) on 100 ounces is 1 USD
        return 1.0
    # pairs quoted in USD: one pip on one lot is 10 USD
    return 10.0


def trade_cost_pips(symbol, direction, entry_time, exit_time, entry_price, spreads):
    """Cost of one trade in pips: one spread at the hour it is paid, plus commission."""
    # longs pay the spread when they open (buy at the ask), shorts when they close
    spread_hour = entry_time.hour if direction == "long" else exit_time.hour
    spread = spreads.loc[(symbol, spread_hour)]
    # commission turned into pips at the trade's price
    commission = commission_usd / pip_value_usd(symbol, entry_price)
    return spread + commission


# ---------------------------------------------------------------------------
# Preparing the candles
# ---------------------------------------------------------------------------

def prepare_candles(candles):
    """Add each day's range, whether it is valid, its range position, and swing points."""
    df = candles.copy().reset_index(drop=True)
    df["ny_date"] = pd.to_datetime(df["ny_date"]).dt.date
    hour = df["ny_time"].dt.hour

    # the range candles of each weekday
    weekdays = ~df["ny_weekday"].isin(["Saturday", "Sunday"])
    in_range = weekdays & (hour >= range_start_hour) & (hour < range_end_hour)
    days = df[in_range].groupby("ny_date").agg(
        range_high=("high", "max"),
        range_low=("low", "min"),
        range_candles=("time", "size"),
    )
    days["range_height"] = days["range_high"] - days["range_low"]
    days["valid_range"] = days["range_candles"] == range_candles_needed

    # range position: how many of the range candles closed in the top half of the range
    range_closes = df[in_range].merge(days[["range_high", "range_low"]], left_on="ny_date", right_index=True)
    middle = (range_closes["range_high"] + range_closes["range_low"]) / 2
    range_closes["top_half"] = range_closes["close"] > middle
    days["closes_in_top_half"] = range_closes.groupby("ny_date")["top_half"].sum()

    # attach each day's range to its candles
    df = df.merge(days[["range_high", "range_low", "range_height", "valid_range", "closes_in_top_half"]],
                  left_on="ny_date", right_index=True, how="left")
    df["valid_range"] = df["valid_range"].fillna(False).astype(bool)

    # where each candle closed: 1 above the range, -1 below, 0 inside
    df["position"] = np.where(df["close"] > df["range_high"], 1, np.where(df["close"] < df["range_low"], -1, 0))

    # swing highs and lows: higher (or lower) than the 2 candles on each side
    swing_high = pd.Series(True, index=df.index)
    swing_low = pd.Series(True, index=df.index)
    for k in range(1, swing_candles + 1):
        swing_high &= (df["high"] > df["high"].shift(k)) & (df["high"] > df["high"].shift(-k))
        swing_low &= (df["low"] < df["low"].shift(k)) & (df["low"] < df["low"].shift(-k))
    df["swing_high"] = swing_high
    df["swing_low"] = swing_low

    # keep only the candles where setups can happen: after 04:00 on a day with a valid range,
    # and before 17:00 on Fridays
    after_range = hour >= range_end_hour
    before_friday_close = (df["ny_weekday"] != "Friday") | (hour < friday_close_hour)
    setup_candles = df[after_range & df["valid_range"] & before_friday_close].reset_index(drop=True)
    return setup_candles


# ---------------------------------------------------------------------------
# Breakouts, stops and trades
# ---------------------------------------------------------------------------

def find_breakouts(sc):
    """Every breakout of every day that closed back inside the range (a re-entry)."""
    positions = sc["position"].to_numpy()
    highs = sc["high"].to_numpy()
    lows = sc["low"].to_numpy()
    rows = []
    # loop through each day's setup candles
    for day, index in sc.groupby("ny_date").indices.items():
        state = "watching"
        for i in range(index[0], index[-1] + 1):
            pos = positions[i]
            # waiting for a candle to close outside the range
            if state == "watching":
                if pos != 0:
                    state = "outside"
                    side = pos
                    start = i
                    extreme = highs[i] if side == 1 else lows[i]
                    extreme_idx = i
                continue
            # still outside on the same side: track the furthest point
            if pos == side:
                if side == 1 and highs[i] > extreme:
                    extreme, extreme_idx = highs[i], i
                if side == -1 and lows[i] < extreme:
                    extreme, extreme_idx = lows[i], i
                continue
            # closed outside on the other side: the old breakout ends without a re-entry, a new one starts
            if pos == -side:
                side = pos
                start = i
                extreme = highs[i] if side == 1 else lows[i]
                extreme_idx = i
                continue
            # closed back inside: a re-entry (the re-entry candle can still extend the furthest point)
            if side == 1 and highs[i] > extreme:
                extreme, extreme_idx = highs[i], i
            if side == -1 and lows[i] < extreme:
                extreme, extreme_idx = lows[i], i
            rows.append({"ny_date": day, "side": side, "start_idx": start, "extreme": extreme,
                         "extreme_idx": extreme_idx, "reentry_idx": i})
            state = "watching"
    return rows


def find_stop(sc, direction, extreme, extreme_idx, reentry_idx, entry, range_high, range_low, range_height):
    """The stop: the furthest point of the breakout, or the nearest swing if that is too far."""
    if abs(extreme - entry) <= large_breakout_multiple * range_height:
        stop, stop_type = extreme, "extreme"
    else:
        # look for swing points between the furthest point and 2 candles before the re-entry
        candidates = range(extreme_idx + 1, reentry_idx - swing_candles + 1)
        if direction == "short":
            levels = [sc.at[j, "high"] for j in candidates if sc.at[j, "swing_high"] and sc.at[j, "high"] > range_high]
        else:
            levels = [sc.at[j, "low"] for j in candidates if sc.at[j, "swing_low"] and sc.at[j, "low"] < range_low]
        if not levels:
            return None, "large_no_swing"
        stop = min(levels) if direction == "short" else max(levels)
        stop_type = "swing"
    # the stop must be on the losing side of the entry
    if (direction == "short" and stop <= entry) or (direction == "long" and stop >= entry):
        return None, "invalid_risk"
    return stop, stop_type


def simulate_trade(opens, highs, lows, closes, direction, entry_idx, last_idx, entry, stop, target, end_reason):
    """Follow a trade candle by candle until the stop, the target or the end of the day."""
    for k in range(entry_idx, last_idx + 1):
        # a gap through the stop or target at the open of a later candle fills at the open
        if k > entry_idx:
            if direction == "short":
                if opens[k] >= stop:
                    return k, opens[k], "stop_gap"
                if opens[k] <= target:
                    return k, opens[k], "target_gap"
            else:
                if opens[k] <= stop:
                    return k, opens[k], "stop_gap"
                if opens[k] >= target:
                    return k, opens[k], "target_gap"
        if direction == "short":
            hit_stop, hit_target = highs[k] >= stop, lows[k] <= target
        else:
            hit_stop, hit_target = lows[k] <= stop, highs[k] >= target
        # a candle that touches both counts as a loss
        if hit_stop and hit_target:
            return k, stop, "both_touched"
        if hit_stop:
            return k, stop, "stop"
        if hit_target:
            return k, target, "target"
        # no stop or target by the last candle of the day: close at its close
        if k == last_idx:
            return k, closes[k], end_reason


# ---------------------------------------------------------------------------
# The main function
# ---------------------------------------------------------------------------

def run_strategy(candles, symbol, start, end, spreads, apply_rules=True):
    """
    Run the strategy on one market between two dates and return every trade.

    candles: 5-minute candles with columns time, open, high, low, close, ny_time, ny_date, ny_weekday
    symbol: the market, for example "EURUSD"
    start, end: first and last New York date to trade, for example "2016-01-01" and "2021-12-31"
    spreads: median spread in pips, indexed by (symbol, New York hour)
    apply_rules: True for the final rules, False for the original strategy (every setup)
    """
    sc = prepare_candles(candles)
    start_date = pd.Timestamp(start).date()
    end_date = pd.Timestamp(end).date()

    opens = sc["open"].to_numpy()
    highs = sc["high"].to_numpy()
    lows = sc["low"].to_numpy()
    closes = sc["close"].to_numpy()
    times = sc["ny_time"]
    day_index = sc.groupby("ny_date").indices

    # build every setup: a breakout that re-entered and has a valid trade
    setups = []
    for b in find_breakouts(sc):
        if not (start_date <= b["ny_date"] <= end_date):
            continue
        index = day_index[b["ny_date"]]
        first, last = index[0], index[-1]
        range_high = sc.at[first, "range_high"]
        range_low = sc.at[first, "range_low"]
        range_height = sc.at[first, "range_height"]
        direction = "short" if b["side"] == 1 else "long"

        # the trade opens at the open of the candle after the re-entry
        entry_idx = b["reentry_idx"] + 1
        if entry_idx > last:
            continue
        entry = opens[entry_idx]
        stop, stop_type = find_stop(sc, direction, b["extreme"], b["extreme_idx"], b["reentry_idx"],
                                    entry, range_high, range_low, range_height)
        if stop is None:
            continue
        risk = abs(entry - stop)
        target = entry - target_r * risk if direction == "short" else entry + target_r * risk

        # how far the breakout went beyond the edge, in range heights
        beyond_edge = b["extreme"] - range_high if direction == "short" else range_low - b["extreme"]
        breakout_distance = beyond_edge / range_height
        closes_in_top_half = sc.at[first, "closes_in_top_half"]

        # the two rules
        if apply_rules:
            if breakout_distance < small_breakout_line:
                continue
            if closes_in_top_half >= mostly_top_closes:
                continue

        end_reason = "friday_close" if sc.at[first, "ny_weekday"] == "Friday" else "end_of_day"
        exit_idx, exit_price, exit_reason = simulate_trade(opens, highs, lows, closes, direction,
                                                           entry_idx, last, entry, stop, target, end_reason)
        setups.append({
            "symbol": symbol,
            "ny_date": b["ny_date"],
            "direction": direction,
            "breakout_time": times[b["start_idx"]],
            "reentry_time": times[b["reentry_idx"]],
            "reentry_idx": b["reentry_idx"],
            "entry_time": times[entry_idx],
            "entry_price": entry,
            "stop": stop,
            "stop_type": stop_type,
            "target": target,
            "risk": risk,
            "exit_time": times[exit_idx],
            "exit_idx": exit_idx,
            "exit_price": exit_price,
            "exit_reason": exit_reason,
            "breakout_distance": breakout_distance,
            "closes_in_top_half": closes_in_top_half,
        })
    setups = pd.DataFrame(setups)
    if setups.empty:
        return setups

    # one trade at a time: a setup is taken only if the previous trade has closed
    taken = []
    last_exit = -1
    for row in setups.sort_values("reentry_idx").itertuples():
        if row.reentry_idx > last_exit:
            taken.append(row.Index)
            last_exit = row.exit_idx
    trades = setups.loc[taken].sort_values("entry_time").reset_index(drop=True)

    # result before costs, in R, pips and USD at 1 lot
    sign = np.where(trades["direction"] == "short", -1, 1)
    trades["result_r"] = sign * (trades["exit_price"] - trades["entry_price"]) / trades["risk"]
    trades["stop_pips"] = trades["risk"] / pip_size[symbol]
    trades["result_pips"] = trades["result_r"] * trades["stop_pips"]
    result_quote = sign * (trades["exit_price"] - trades["entry_price"]) * lot_units[symbol]
    trades["result_usd"] = result_quote / trades["exit_price"] if symbol == "USDJPY" else result_quote

    # the cost of each trade, in pips, R and USD
    trades["cost_pips"] = [trade_cost_pips(symbol, t.direction, t.entry_time, t.exit_time, t.entry_price, spreads)
                           for t in trades.itertuples()]
    trades["cost_r"] = trades["cost_pips"] / trades["stop_pips"]
    trades["cost_usd"] = trades["cost_pips"] * [pip_value_usd(symbol, p) for p in trades["entry_price"]]

    # result after costs
    trades["result_r_net"] = trades["result_r"] - trades["cost_r"]
    trades["result_usd_net"] = trades["result_usd"] - trades["cost_usd"]
    return trades.drop(columns=["reentry_idx", "exit_idx"])