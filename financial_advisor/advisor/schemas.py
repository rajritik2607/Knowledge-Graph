"""Domain entity and edge schemas used as Graphiti custom types.

Graphiti supports user-defined Pydantic entity / edge types so the extraction
LLM produces strongly-typed nodes instead of generic ones. Keeping the schema
focused on what a financial advisor needs to reason about: who the customer
is, what they own / owe, what they spend on, and what they're trying to
achieve.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Entity types
# ---------------------------------------------------------------------------

class Customer(BaseModel):
    """An individual the advisor is serving."""

    full_name: Optional[str] = Field(None, description="Customer's legal full name")
    age: Optional[int] = Field(None, description="Age in years")
    occupation: Optional[str] = Field(None, description="Current occupation / role")
    annual_income: Optional[float] = Field(None, description="Gross annual income in USD")
    risk_tolerance: Optional[str] = Field(
        None,
        description="Self-reported risk tolerance: conservative | moderate | aggressive",
    )


class Account(BaseModel):
    """A financial account held by the customer (checking, savings, brokerage, retirement, credit card, loan)."""

    account_type: Optional[str] = Field(
        None, description="checking | savings | brokerage | retirement | credit_card | loan | mortgage"
    )
    institution: Optional[str] = Field(None, description="Bank or brokerage name")
    balance: Optional[float] = Field(None, description="Current balance in USD (negative for debt)")
    interest_rate: Optional[float] = Field(None, description="APR / APY as decimal, e.g. 0.045")


class Asset(BaseModel):
    """A specific holding inside an account (stock, ETF, crypto, real estate)."""

    symbol: Optional[str] = Field(None, description="Ticker or identifier, e.g. VTI, BTC")
    asset_class: Optional[str] = Field(
        None, description="equity | bond | etf | crypto | real_estate | cash | commodity"
    )
    quantity: Optional[float] = Field(None, description="Units held")
    market_value: Optional[float] = Field(None, description="Most recent market value in USD")


class Transaction(BaseModel):
    """A single inflow or outflow on an account."""

    amount: Optional[float] = Field(None, description="Signed amount in USD (negative = outflow)")
    merchant: Optional[str] = Field(None, description="Merchant or counterparty name")
    category: Optional[str] = Field(
        None,
        description="groceries | dining | rent | utilities | transport | entertainment | "
        "healthcare | education | subscription | income | transfer | investment | other",
    )
    occurred_at: Optional[datetime] = Field(None, description="When the transaction posted")


class FinancialGoal(BaseModel):
    """A goal the customer is working toward (retirement, house, emergency fund, debt payoff)."""

    name: Optional[str] = Field(None, description="Short goal name, e.g. 'Down payment'")
    target_amount: Optional[float] = Field(None, description="Target amount in USD")
    current_amount: Optional[float] = Field(None, description="Amount saved so far in USD")
    target_date: Optional[datetime] = Field(None, description="When the goal should be reached")
    priority: Optional[str] = Field(None, description="low | medium | high")


class LifeEvent(BaseModel):
    """A significant life event with financial impact (marriage, child, job change, home purchase)."""

    event_type: Optional[str] = Field(None, description="marriage | child | job_change | relocation | retirement | inheritance | medical")
    occurred_at: Optional[datetime] = Field(None, description="When the event happened or is expected")
    financial_impact: Optional[float] = Field(None, description="Estimated $ impact, positive or negative")


class RiskFactor(BaseModel):
    """A condition that increases financial risk (high-interest debt, no emergency fund, concentrated position)."""

    description: Optional[str] = Field(None, description="What the risk is")
    severity: Optional[str] = Field(None, description="low | medium | high")


# ---------------------------------------------------------------------------
# Edge types — relationships the advisor reasons over
# ---------------------------------------------------------------------------

class Owns(BaseModel):
    """Customer -> Account / Asset ownership."""

    since: Optional[datetime] = Field(None, description="When ownership began")


class HoldsAsset(BaseModel):
    """Account -> Asset (asset is held inside this account)."""

    allocation_pct: Optional[float] = Field(
        None, description="What % of the account this asset represents"
    )


class HasGoal(BaseModel):
    """Customer -> FinancialGoal."""

    monthly_contribution: Optional[float] = Field(
        None, description="Recurring monthly contribution toward the goal in USD"
    )


class ExperiencedEvent(BaseModel):
    """Customer -> LifeEvent."""


class TransactedOn(BaseModel):
    """Transaction -> Account."""


class ExposedTo(BaseModel):
    """Customer -> RiskFactor."""

    detected_at: Optional[datetime] = Field(None, description="When the risk was identified")


# ---------------------------------------------------------------------------
# Registries consumed by Graphiti
# ---------------------------------------------------------------------------

ENTITY_TYPES: dict[str, type[BaseModel]] = {
    "Customer": Customer,
    "Account": Account,
    "Asset": Asset,
    "Transaction": Transaction,
    "FinancialGoal": FinancialGoal,
    "LifeEvent": LifeEvent,
    "RiskFactor": RiskFactor,
}

EDGE_TYPES: dict[str, type[BaseModel]] = {
    "OWNS": Owns,
    "HOLDS_ASSET": HoldsAsset,
    "HAS_GOAL": HasGoal,
    "EXPERIENCED_EVENT": ExperiencedEvent,
    "TRANSACTED_ON": TransactedOn,
    "EXPOSED_TO": ExposedTo,
}

# Which edge types may connect which (source, target) entity pairs.
EDGE_TYPE_MAP: dict[tuple[str, str], list[str]] = {
    ("Customer", "Account"): ["OWNS"],
    ("Customer", "Asset"): ["OWNS"],
    ("Customer", "FinancialGoal"): ["HAS_GOAL"],
    ("Customer", "LifeEvent"): ["EXPERIENCED_EVENT"],
    ("Customer", "RiskFactor"): ["EXPOSED_TO"],
    ("Account", "Asset"): ["HOLDS_ASSET"],
    ("Transaction", "Account"): ["TRANSACTED_ON"],
}
