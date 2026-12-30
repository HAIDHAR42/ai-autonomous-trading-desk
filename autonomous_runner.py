"""
Autonomous market runner.

Fetches fresh Tiingo quotes and H1/M15 candles, applies the pure strategy,
then routes its proposal through the existing AI Brain and risk controls.
It only prepares DEMO paper-order requests; it never executes orders.
"""

from strategy_engine import AutonomousStrategy


class AutonomousRunner:
    def __init__(
        self,
        brain,
        history_provider,
        market_data_provider,
        strategy=None,
    ):
        self.brain = brain
        self.history_provider = history_provider
        self.market_data_provider = market_data_provider
        self.strategy = strategy or AutonomousStrategy()

    def run_symbol(self, symbol: str, market: str) -> dict:
        symbol = symbol.strip().upper()
        market = market.strip().upper()
        if not symbol:
            raise ValueError("Symbol is required.")
        if market not in ("CRYPTO", "FOREX"):
            raise ValueError("Market must be CRYPTO or FOREX.")

        # Fetch fresh quote and candles for this scan; never rely on stale
        # dashboard/session values when making an autonomous proposal.
        quote = (
            self.market_data_provider.get_crypto_price(symbol)
            if market == "CRYPTO"
            else self.market_data_provider.get_forex_price(symbol)
        )
        if quote.get("market") != market or quote.get("symbol", "").upper() != symbol:
            raise ValueError("Tiingo quote does not match the requested market.")

        price = self.brain.prices_agent.process_price(
            symbol=quote["symbol"],
            market=quote["market"],
            bid=quote.get("bid"),
            ask=quote.get("ask"),
            source=quote["source"],
            timestamp=quote["timestamp"],
            last_price=quote.get("last_price"),
            price_type=quote.get("price_type", "BID_ASK"),
        )
        entry_price = price.reference_price

        trend_rows = self.history_provider.get_candles(
            symbol, market, resample_freq="1hour"
        )
        entry_rows = self.history_provider.get_candles(
            symbol, market, resample_freq="15min"
        )
        proposal = self.strategy.analyze(trend_rows, entry_rows)

        self.brain.research_agent.analyze(
            symbol=symbol,
            market=market,
            trend=proposal.trend,
            sentiment="UNKNOWN",
            findings=[
                "Trend derived from Tiingo H1 candles by AutonomousStrategy.",
                "Entry confirmation derived from Tiingo M15 candles.",
                proposal.reason,
            ],
        )
        self.brain.signals_agent.generate_signal(
            symbol=symbol,
            market=market,
            action=proposal.action,
            entry_price=proposal.entry_price or entry_price,
            stop_loss=proposal.stop_loss,
            take_profit=proposal.take_profit,
            confidence=proposal.confidence,
            reason=proposal.reason,
        )

        decision = self.brain.analyze_market(
            symbol, market, account_mode="DEMO"
        )
        return {
            "symbol": symbol,
            "market": market,
            "strategy": {
                "action": proposal.action,
                "confidence": proposal.confidence,
                "trend": proposal.trend,
                "reason": proposal.reason,
                "entry_price": (
                    str(proposal.entry_price)
                    if proposal.entry_price is not None else None
                ),
                "stop_loss": (
                    str(proposal.stop_loss)
                    if proposal.stop_loss is not None else None
                ),
                "take_profit": (
                    str(proposal.take_profit)
                    if proposal.take_profit is not None else None
                ),
                "diagnostics": getattr(proposal, "diagnostics", {}),
            },
            "brain_decision": decision,
            "execution_enabled": False,
            "real_trading_enabled": False,
        }
