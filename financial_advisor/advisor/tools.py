"""OpenAI tool / function definitions exposed to the advisor agent."""

from __future__ import annotations

TOOLS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "search_graph",
            "description": (
                "Search the customer's knowledge graph for facts relevant to a "
                "natural-language query. Returns a list of timestamped facts "
                "(edges) such as account balances, holdings, goals, transactions, "
                "and life events. Call this whenever you need specifics about the "
                "customer before answering."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Natural-language query, e.g. 'credit card debt and APR'.",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum facts to return (default 10, max 25).",
                        "default": 10,
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "record_note",
            "description": (
                "Persist a free-form note about the customer into the knowledge "
                "graph. Use for things the customer just told you in chat — a new "
                "job, a goal, a life event, a stated preference. The note will be "
                "parsed into entities and relationships automatically."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Short title for the note, e.g. 'Got promoted to Sr Eng'.",
                    },
                    "content": {
                        "type": "string",
                        "description": "Full text of the note in natural language.",
                    },
                },
                "required": ["title", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "record_data",
            "description": (
                "Persist structured data (transactions, account snapshot, "
                "portfolio holdings) into the knowledge graph. Pass a JSON "
                "object or array; entities will be extracted automatically."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Short title, e.g. 'October transactions'.",
                    },
                    "payload": {
                        "type": "object",
                        "description": "Arbitrary JSON object or array of records.",
                        "additionalProperties": True,
                    },
                },
                "required": ["title", "payload"],
            },
        },
    },
]
