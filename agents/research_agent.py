"""
Research Agent
Analyzes market conditions, technical data, news, and strategy research.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class ResearchReport:
    symbol: str
    market: str
    trend: str
    sentiment: str
    findings: list[str] = field(default_factory=list)
    timestamp: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def validate(self) -> bool:
        if self.market.upper() not in ("CRYPTO", "FOREX"):
            raise ValueError("Unsupported market")

        if not self.symbol.strip():
            raise ValueError("Symbol is required")

        if self.trend.upper() not in ("BULLISH", "BEARISH", "SIDEWAYS", "UNKNOWN"):
            raise ValueError("Invalid trend")

        return True


class ResearchAgent:
    def __init__(self):
        self.name = "Research Agent"
        self.reports: dict[str, ResearchReport] = {}

    def analyze(
        self,
        symbol: str,
        market: str,
        trend: str = "UNKNOWN",
        sentiment: str = "UNKNOWN",
        findings: list[str] | None = None,
    ) -> ResearchReport:

        report = ResearchReport(
            symbol=symbol.upper(),
            market=market.upper(),
            trend=trend.upper(),
            sentiment=sentiment.upper(),
            findings=findings or [],
        )

        report.validate()
        self.reports[report.symbol] = report

        return report

    def get_report(self, symbol: str) -> ResearchReport | None:
        return self.reports.get(symbol.upper())

    def get_all_reports(self) -> list[ResearchReport]:
        return list(self.reports.values())
