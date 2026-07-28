"""Seed a demo customer into the Graphiti graph.

Run once before chatting so the agent has something concrete to reason over:

    python -m financial_advisor.scripts.seed_demo
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv

from advisor.graph_manager import FinancialGraphManager

CUSTOMER_ID = "cust_001"


async def main() -> None:
    load_dotenv()
    graph = FinancialGraphManager()
    await graph.connect()
    try:
        now = datetime.now(timezone.utc)

        await graph.add_text_episode(
            customer_id=CUSTOMER_ID,
            name="Customer intake",
            content=(
                "Jamie Chen is a 32-year-old software engineer in Austin, TX. "
                "Annual income $145,000. Self-describes risk tolerance as moderate. "
                "Married, no children yet."
            ),
            source_description="intake_form",
            reference_time=now - timedelta(days=120),
        )

        await graph.add_structured_episode(
            customer_id=CUSTOMER_ID,
            name="Account snapshot - Oct",
            payload={
                "accounts": [
                    {"type": "checking", "institution": "Chase", "balance": 8200.00},
                    {"type": "savings", "institution": "Ally", "balance": 22500.00, "apy": 0.043},
                    {"type": "brokerage", "institution": "Fidelity", "balance": 64300.00},
                    {"type": "retirement_401k", "institution": "Fidelity", "balance": 118400.00},
                    {"type": "credit_card", "institution": "Amex", "balance": -3200.00, "apr": 0.2399},
                    {"type": "mortgage", "institution": "Rocket", "balance": -312000.00, "apr": 0.0625},
                ]
            },
            source_description="bank_aggregator",
            reference_time=now - timedelta(days=15),
        )

        await graph.add_structured_episode(
            customer_id=CUSTOMER_ID,
            name="Brokerage holdings",
            payload={
                "account": "Fidelity brokerage",
                "holdings": [
                    {"symbol": "VTI", "asset_class": "etf", "quantity": 120, "market_value": 32400},
                    {"symbol": "VXUS", "asset_class": "etf", "quantity": 90, "market_value": 5400},
                    {"symbol": "NVDA", "asset_class": "equity", "quantity": 40, "market_value": 24500},
                    {"symbol": "BTC", "asset_class": "crypto", "quantity": 0.03, "market_value": 2000},
                ],
            },
            source_description="brokerage_export",
            reference_time=now - timedelta(days=15),
        )

        await graph.add_text_episode(
            customer_id=CUSTOMER_ID,
            name="Stated goals",
            content=(
                "Jamie wants to save $80,000 for a home down payment within 3 years. "
                "Also wants to retire by 55 with $2.5M. Priority on the down payment is high."
            ),
            source_description="planning_session",
            reference_time=now - timedelta(days=90),
        )

        await graph.add_structured_episode(
            customer_id=CUSTOMER_ID,
            name="Recent transactions",
            payload={
                "transactions": [
                    {"date": "2026-05-28", "amount": -1850, "merchant": "Greystar", "category": "rent"},
                    {"date": "2026-05-30", "amount": 5600, "merchant": "ACME Corp", "category": "income"},
                    {"date": "2026-06-01", "amount": -320, "merchant": "HEB", "category": "groceries"},
                    {"date": "2026-06-02", "amount": -89, "merchant": "Netflix+Spotify", "category": "subscription"},
                    {"date": "2026-06-03", "amount": -1200, "merchant": "Fidelity Transfer", "category": "investment"},
                ]
            },
            source_description="bank_aggregator",
            reference_time=now - timedelta(days=3),
        )

        await graph.add_text_episode(
            customer_id=CUSTOMER_ID,
            name="Life update",
            content="Jamie and partner are planning to start a family within the next 2 years.",
            source_description="chat_note",
            reference_time=now - timedelta(days=20),
        )

        print(f"Seeded demo data for customer '{CUSTOMER_ID}'.")
    finally:
        await graph.close()


if __name__ == "__main__":
    asyncio.run(main())
