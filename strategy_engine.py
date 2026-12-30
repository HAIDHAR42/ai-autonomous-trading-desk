"""
Autonomous multi-timeframe technical strategy.

This module is deliberately pure: it analyzes supplied OHLC candles and
returns a signal proposal. It does not execute or persist trades.
"""

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Iterable


@dataclass(frozen=True)
class Candle:
    timestamp: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal = Decimal("0")


@dataclass(frozen=True)
class StrategySignal:
    action: str
    confidence: int
    entry_price: Decimal | None
    stop_loss: Decimal | None
    take_profit: Decimal | None
    trend: str
    reason: str
    atr: Decimal | None
    diagnostics: dict = field(default_factory=dict)


def _decimal(value, field):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"Invalid candle {field}.")
    if not result.is_finite():
        raise ValueError(f"Candle {field} must be finite.")
    return result


def normalize_candles(rows: Iterable[dict]) -> list[Candle]:
    candles = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Each candle must be a dictionary.")
        candle = Candle(
            timestamp=str(row.get("date", row.get("timestamp", ""))),
            open=_decimal(row.get("open"), "open"),
            high=_decimal(row.get("high"), "high"),
            low=_decimal(row.get("low"), "low"),
            close=_decimal(row.get("close"), "close"),
            volume=_decimal(row.get("volume", 0), "volume"),
        )
        if min(candle.open, candle.high, candle.low, candle.close) <= 0:
            raise ValueError("OHLC prices must be positive.")
        if candle.high < max(candle.open, candle.close, candle.low):
            raise ValueError("Candle high is inconsistent.")
        if candle.low > min(candle.open, candle.close, candle.high):
            raise ValueError("Candle low is inconsistent.")
        if candle.volume < 0:
            raise ValueError("Candle volume cannot be negative.")
        candles.append(candle)
    candles.sort(key=lambda item: item.timestamp)
    return candles


def ema(values: list[Decimal], period: int) -> list[Decimal]:
    if period <= 0:
        raise ValueError("EMA period must be positive.")
    if len(values) < period:
        return []
    multiplier = Decimal("2") / Decimal(period + 1)
    current = sum(values[:period]) / Decimal(period)
    result = [current]
    for value in values[period:]:
        current = (value - current) * multiplier + current
        result.append(current)
    return result


def rsi(values: list[Decimal], period: int = 14) -> Decimal | None:
    if period <= 0 or len(values) <= period:
        return None
    gains = []
    losses = []
    for previous, current in zip(values[:-1], values[1:]):
        change = current - previous
        gains.append(max(change, Decimal("0")))
        losses.append(max(-change, Decimal("0")))
    avg_gain = sum(gains[:period]) / Decimal(period)
    avg_loss = sum(losses[:period]) / Decimal(period)
    for gain, loss in zip(gains[period:], losses[period:]):
        avg_gain = (avg_gain * (period - 1) + gain) / Decimal(period)
        avg_loss = (avg_loss * (period - 1) + loss) / Decimal(period)
    if avg_loss == 0:
        return Decimal("100") if avg_gain > 0 else Decimal("50")
    rs = avg_gain / avg_loss
    return Decimal("100") - (Decimal("100") / (Decimal("1") + rs))


def atr(candles: list[Candle], period: int = 14) -> Decimal | None:
    if period <= 0 or len(candles) <= period:
        return None
    ranges = []
    for previous, current in zip(candles[:-1], candles[1:]):
        ranges.append(max(
            current.high - current.low,
            abs(current.high - previous.close),
            abs(current.low - previous.close),
        ))
    value = sum(ranges[:period]) / Decimal(period)
    for current_range in ranges[period:]:
        value = (value * (period - 1) + current_range) / Decimal(period)
    return value


def _display(value):
    return str(value) if value is not None else None


def market_structure(candles: list[Candle], left: int = 2, right: int = 2) -> dict:
    """Return confirmed swing structure, BOS and liquidity-sweep diagnostics."""
    if left < 1 or right < 1:
        raise ValueError("Market-structure pivot windows must be positive.")
    highs = [c.high for c in candles]
    lows = [c.low for c in candles]
    swing_highs, swing_lows = [], []
    for index in range(left, len(candles) - right):
        high, low = highs[index], lows[index]
        if all(high > x for x in highs[index-left:index]) and all(high >= x for x in highs[index+1:index+right+1]):
            swing_highs.append((index, high))
        if all(low < x for x in lows[index-left:index]) and all(low <= x for x in lows[index+1:index+right+1]):
            swing_lows.append((index, low))
    last_close = candles[-1].close if candles else None
    latest_highs, latest_lows = swing_highs[-2:], swing_lows[-2:]
    high_pattern = "UNCONFIRMED"
    low_pattern = "UNCONFIRMED"
    if len(latest_highs) == 2:
        high_pattern = "HH" if latest_highs[-1][1] > latest_highs[-2][1] else ("LH" if latest_highs[-1][1] < latest_highs[-2][1] else "EQH")
    if len(latest_lows) == 2:
        low_pattern = "HL" if latest_lows[-1][1] > latest_lows[-2][1] else ("LL" if latest_lows[-1][1] < latest_lows[-2][1] else "EQL")
    if high_pattern == "HH" and low_pattern == "HL":
        bias = "BULLISH"
    elif high_pattern == "LH" and low_pattern == "LL":
        bias = "BEARISH"
    else:
        bias = "MIXED" if latest_highs and latest_lows else "UNCONFIRMED"
    swing_high = latest_highs[-1][1] if latest_highs else None
    swing_low = latest_lows[-1][1] if latest_lows else None
    bullish_bos = bool(swing_high is not None and last_close > swing_high)
    bearish_bos = bool(swing_low is not None and last_close < swing_low)
    bullish_sweep = bool(swing_low is not None and candles[-1].low < swing_low and last_close > swing_low) if candles else False
    bearish_sweep = bool(swing_high is not None and candles[-1].high > swing_high and last_close < swing_high) if candles else False
    return {
        "swing_high_pattern": high_pattern, "swing_low_pattern": low_pattern,
        "structure_bias": bias,
        "last_confirmed_swing_high": _display(swing_high),
        "last_confirmed_swing_low": _display(swing_low),
        "bullish_bos": bullish_bos, "bearish_bos": bearish_bos,
        "bullish_liquidity_sweep": bullish_sweep, "bearish_liquidity_sweep": bearish_sweep,
        "confirmed_swing_highs": len(swing_highs), "confirmed_swing_lows": len(swing_lows),
        "pivot_left_bars": left, "pivot_right_bars": right,
    }


class AutonomousStrategy:
    """H1 trend filter + M15 EMA20 pullback confirmation."""

    def __init__(
        self,
        trend_fast: int = 50,
        trend_slow: int = 200,
        entry_ema: int = 20,
        rsi_period: int = 14,
        atr_period: int = 14,
        stop_atr_multiple: Decimal = Decimal("1.5"),
        target_atr_multiple: Decimal = Decimal("3.0"),
        minimum_confidence: int = 70,
    ):
        if not (0 < trend_fast < trend_slow):
            raise ValueError("Trend EMA periods must be positive and ordered.")
        if entry_ema <= 0 or rsi_period <= 0 or atr_period <= 0:
            raise ValueError("Indicator periods must be positive.")
        if minimum_confidence < 1 or minimum_confidence > 100:
            raise ValueError("Minimum confidence must be 1-100.")
        self.trend_fast = trend_fast
        self.trend_slow = trend_slow
        self.entry_ema = entry_ema
        self.rsi_period = rsi_period
        self.atr_period = atr_period
        self.stop_multiple = _decimal(stop_atr_multiple, "stop multiplier")
        self.target_multiple = _decimal(target_atr_multiple, "target multiplier")
        self.minimum_confidence = minimum_confidence
        if self.stop_multiple <= 0 or self.target_multiple <= self.stop_multiple:
            raise ValueError("Target ATR multiple must exceed positive stop multiple.")

    def analyze(self, trend_rows, entry_rows) -> StrategySignal:
        trend = normalize_candles(trend_rows)
        entry = normalize_candles(entry_rows)
        required_trend = self.trend_slow + 1
        required_entry = max(self.entry_ema + 1, self.rsi_period + 1, self.atr_period + 1)
        base_diagnostics = {
            "h1_candles_received": len(trend),
            "h1_candles_required": required_trend,
            "m15_candles_received": len(entry),
            "m15_candles_required": required_entry,
            "trend_ema_fast_period": self.trend_fast,
            "trend_ema_slow_period": self.trend_slow,
            "entry_ema_period": self.entry_ema,
            "rsi_period": self.rsi_period,
            "atr_period": self.atr_period,
            "minimum_confidence": self.minimum_confidence,
        }
        if len(trend) < required_trend or len(entry) < required_entry:
            missing = []
            if len(trend) < required_trend:
                missing.append(f"H1 candles {len(trend)}/{required_trend}")
            if len(entry) < required_entry:
                missing.append(f"M15 candles {len(entry)}/{required_entry}")
            return StrategySignal(
                "HOLD", 0, None, None, None, "UNKNOWN",
                "Insufficient candles: " + "; ".join(missing) + ".",
                None, {**base_diagnostics, "blocked_by": "insufficient_candles"},
            )

        trend_closes = [c.close for c in trend]
        entry_closes = [c.close for c in entry]
        fast_values = ema(trend_closes, self.trend_fast)
        slow_values = ema(trend_closes, self.trend_slow)
        entry_values = ema(entry_closes, self.entry_ema)
        momentum = rsi(entry_closes, self.rsi_period)
        volatility = atr(entry, self.atr_period)

        if not fast_values or not slow_values or not entry_values or momentum is None or volatility is None or volatility <= 0:
            return StrategySignal(
                "HOLD", 0, None, None, None, "UNKNOWN",
                "Indicators could not be calculated safely.", volatility,
                {**base_diagnostics, "blocked_by": "indicator_calculation"},
            )

        fast_now, slow_now = fast_values[-1], slow_values[-1]
        entry_ema_now = entry_values[-1]
        last = entry[-1].close
        previous = entry[-2].close
        previous_ema = entry_values[-2]
        trend_name = "BULLISH" if fast_now > slow_now and trend_closes[-1] > slow_now else (
            "BEARISH" if fast_now < slow_now and trend_closes[-1] < slow_now else "SIDEWAYS"
        )

        bullish_pullback_reclaim = previous <= previous_ema and last > entry_ema_now
        bearish_pullback_reject = previous >= previous_ema and last < entry_ema_now
        bullish_rsi_ok = Decimal("50") <= momentum < Decimal("70")
        bearish_rsi_ok = Decimal("30") < momentum <= Decimal("50")
        structure = market_structure(entry)

        diagnostics = {
            **base_diagnostics,
            "h1_ema_fast": _display(fast_now),
            "h1_ema_slow": _display(slow_now),
            "h1_latest_close": _display(trend_closes[-1]),
            "m15_ema_current": _display(entry_ema_now),
            "m15_ema_previous": _display(previous_ema),
            "m15_previous_close": _display(previous),
            "m15_latest_close": _display(last),
            "rsi": _display(momentum),
            "atr": _display(volatility),
            "h1_trend": trend_name,
            "bullish_pullback_reclaim": bullish_pullback_reclaim,
            "bearish_pullback_reject": bearish_pullback_reject,
            "buy_rsi_range_passed": bullish_rsi_ok,
            "sell_rsi_range_passed": bearish_rsi_ok,
            **structure,
        }

        action = "HOLD"
        confidence = 0
        if trend_name == "BULLISH" and bullish_pullback_reclaim and bullish_rsi_ok and structure["structure_bias"] == "BULLISH" and structure["bullish_bos"]:
            action, confidence = "BUY", 75
            reason = "H1 bullish trend; M15 EMA reclaim and RSI confirmed; HH/HL structure and bullish BOS confirmed."
        elif trend_name == "BEARISH" and bearish_pullback_reject and bearish_rsi_ok and structure["structure_bias"] == "BEARISH" and structure["bearish_bos"]:
            action, confidence = "SELL", 75
            reason = "H1 bearish trend; M15 EMA rejection and RSI confirmed; LH/LL structure and bearish BOS confirmed."
        else:
            blockers = []
            if trend_name == "SIDEWAYS":
                blockers.append("H1 EMA trend filter is SIDEWAYS; no directional trend is confirmed")
            elif trend_name == "BULLISH":
                if not bullish_pullback_reclaim:
                    blockers.append("M15 price has not confirmed a reclaim above EMA")
                if not bullish_rsi_ok:
                    blockers.append(f"M15 RSI {momentum:.2f} is outside the BUY range [50, 70)")
                if structure["structure_bias"] != "BULLISH":
                    blockers.append("M15 structure is not HH/HL bullish")
                if not structure["bullish_bos"]:
                    blockers.append("M15 bullish BOS has not been confirmed")
            elif trend_name == "BEARISH":
                if not bearish_pullback_reject:
                    blockers.append("M15 price has not confirmed a rejection below EMA")
                if not bearish_rsi_ok:
                    blockers.append(f"M15 RSI {momentum:.2f} is outside the SELL range (30, 50]")
                if structure["structure_bias"] != "BEARISH":
                    blockers.append("M15 structure is not LH/LL bearish")
                if not structure["bearish_bos"]:
                    blockers.append("M15 bearish BOS has not been confirmed")
            reason = "; ".join(blockers) if blockers else "No confirmed multi-timeframe setup."
            diagnostics["blocked_by"] = blockers or ["no_confirmed_setup"]

        if confidence < self.minimum_confidence:
            action, confidence = "HOLD", 0

        diagnostics["action"] = action
        diagnostics["confidence"] = confidence
        diagnostics["reason"] = reason

        if action == "HOLD":
            return StrategySignal(action, confidence, None, None, None, trend_name, reason, volatility, diagnostics)

        stop_distance = volatility * self.stop_multiple
        target_distance = volatility * self.target_multiple
        if action == "BUY":
            stop = last - stop_distance
            target = last + target_distance
        else:
            stop = last + stop_distance
            target = last - target_distance

        if stop <= 0 or target <= 0:
            reason = "Calculated risk levels were invalid; trade blocked."
            diagnostics["blocked_by"] = "invalid_risk_levels"
            diagnostics["reason"] = reason
            return StrategySignal("HOLD", 0, None, None, None, trend_name, reason, volatility, diagnostics)

        diagnostics["entry_price"] = _display(last)
        diagnostics["stop_loss"] = _display(stop)
        diagnostics["take_profit"] = _display(target)
        return StrategySignal(action, confidence, last, stop, target, trend_name, reason, volatility, diagnostics)
