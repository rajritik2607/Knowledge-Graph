# Intelligent Customer Financial Advisor (Graphiti)

A single-customer financial advisor agent that uses
[**Graphiti**](https://github.com/getzep/graphiti) — Zep's temporal knowledge
graph framework on top of Neo4j — as long-term memory, and OpenAI for
reasoning.

The agent ingests free-form notes and structured data (transactions, account
snapshots, holdings, life events) into a typed knowledge graph, then answers
questions and gives advice grounded in that graph.

## Why Graphiti

Traditional vector RAG forgets *when* facts were true. A financial advisor
constantly needs to know "what's the current balance?" vs "what was it last
quarter?". Graphiti stores edges with `valid_at` / `invalid_at` timestamps and
returns the temporally-correct fact at query time.

## Architecture

```
┌──────────┐   chat   ┌──────────────────────┐  tools  ┌──────────────────┐
│  user    │ ───────▶ │ FinancialAdvisorAgent│ ──────▶ │ FinancialGraph   │
│ (CLI)    │ ◀─────── │   (OpenAI loop)      │ ◀────── │ Manager (Graphiti)│
└──────────┘  reply   └──────────────────────┘  facts  └────────┬─────────┘
                                                                │
                                                          ┌─────▼─────┐
                                                          │  Neo4j    │
                                                          └───────────┘
```

Typed entities & edges (see [advisor/schemas.py](advisor/schemas.py)):

- **Entities:** Customer, Account, Asset, Transaction, FinancialGoal, LifeEvent, RiskFactor
- **Edges:** OWNS, HOLDS_ASSET, HAS_GOAL, EXPERIENCED_EVENT, TRANSACTED_ON, EXPOSED_TO

## Setup

1. Run Neo4j 5.x locally (Docker is easiest):

    ```bash
    docker run -d --name neo4j-advisor \
      -p 7474:7474 -p 7687:7687 \
      -e NEO4J_AUTH=neo4j/changeme \
      neo4j:5.22
    ```

2. Install Python deps (Python 3.10+):

    ```bash
    cd financial_advisor
    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    ```

3. Configure env:

    ```bash
    cp .env.example .env
    # edit .env with your OPENAI_API_KEY and Neo4j credentials
    ```

4. Seed the demo customer:

    ```bash
    python -m scripts.seed_demo
    ```

5. Chat:

    ```bash
    python main.py
    ```

## Example session

```
you: How am I tracking against my down-payment goal?
advisor: You're targeting $80,000 in 3 years (high priority). Liquid savings
toward it: $22,500 in the Ally savings account (4.3% APY) ≈ 28% of goal.
At the current ~$1,200/mo investment cadence + savings growth you'd land near
$58k in 36 months — about $22k short. To close the gap you'd need ~$1,600/mo
additional, or to keep contributing $1,200/mo and extend the timeline ~10 mo.
…
```

## Project layout

```
financial_advisor/
├── advisor/
│   ├── __init__.py
│   ├── agent.py          # OpenAI tool-using loop
│   ├── graph_manager.py  # Graphiti wrapper
│   ├── schemas.py        # Typed entities & edges
│   ├── prompts.py        # System prompt
│   └── tools.py          # OpenAI tool definitions
├── scripts/
│   └── seed_demo.py      # Loads a sample customer
├── main.py               # Interactive CLI
├── requirements.txt
├── .env.example
└── README.md
```

## Notes

- Each customer is a separate `group_id` in Graphiti, so the same Neo4j
  instance can serve many customers without cross-contamination.
- The agent is **not** a licensed fiduciary; it includes disclaimers when
  giving allocation or tax advice.
- Tool budget per turn is capped at 6 iterations (see `MAX_TOOL_ITERATIONS`
  in [advisor/agent.py](advisor/agent.py)) to prevent runaway loops.
