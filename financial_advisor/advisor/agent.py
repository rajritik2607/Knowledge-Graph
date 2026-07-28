"""The advisor agent: an OpenAI tool-using loop wired to a Graphiti graph."""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Optional

from openai import AsyncOpenAI

from .graph_manager import FinancialGraphManager
from .prompts import SYSTEM_PROMPT
from .tools import TOOLS

logger = logging.getLogger(__name__)

MAX_TOOL_ITERATIONS = 6


class FinancialAdvisorAgent:
    """Single-customer financial advisor.

    Lifecycle:
        agent = FinancialAdvisorAgent(customer_id="cust_001")
        await agent.start()
        reply = await agent.chat("How am I tracking against my down-payment goal?")
        await agent.stop()
    """

    def __init__(
        self,
        customer_id: str,
        *,
        graph: Optional[FinancialGraphManager] = None,
        openai_client: Optional[AsyncOpenAI] = None,
        model: Optional[str] = None,
    ) -> None:
        self.customer_id = customer_id
        self.graph = graph or FinancialGraphManager()
        self.client = openai_client or AsyncOpenAI()
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.messages: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    async def start(self) -> None:
        await self.graph.connect()
        snapshot = await self.graph.customer_snapshot(self.customer_id)
        self.messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "system",
                "content": (
                    f"Customer ID: {self.customer_id}\n"
                    f"Known facts on file:\n{snapshot}"
                ),
            },
        ]

    async def stop(self) -> None:
        await self.graph.close()

    # ------------------------------------------------------------------
    # Chat loop
    # ------------------------------------------------------------------
    async def chat(self, user_message: str) -> str:
        self.messages.append({"role": "user", "content": user_message})

        for _ in range(MAX_TOOL_ITERATIONS):
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=self.messages,
                tools=TOOLS,
                tool_choice="auto",
            )
            msg = response.choices[0].message

            # Persist assistant turn (with tool_calls if any) verbatim.
            self.messages.append(
                {
                    "role": "assistant",
                    "content": msg.content,
                    "tool_calls": [tc.model_dump() for tc in (msg.tool_calls or [])] or None,
                }
            )

            if not msg.tool_calls:
                return msg.content or ""

            for tool_call in msg.tool_calls:
                result = await self._dispatch_tool(
                    tool_call.function.name,
                    tool_call.function.arguments,
                )
                self.messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    }
                )

        return (
            "I wasn't able to finish reasoning about that within my tool budget. "
            "Could you rephrase or narrow the question?"
        )

    # ------------------------------------------------------------------
    # Tool dispatch
    # ------------------------------------------------------------------
    async def _dispatch_tool(self, name: str, raw_args: str) -> str:
        try:
            args = json.loads(raw_args or "{}")
        except json.JSONDecodeError as exc:
            return f"ERROR: tool arguments were not valid JSON: {exc}"

        try:
            if name == "search_graph":
                limit = min(int(args.get("limit", 10)), 25)
                hits = await self.graph.search(
                    args["query"], customer_id=self.customer_id, limit=limit
                )
                if not hits:
                    return "No matching facts found."
                return "\n".join(h.to_line() for h in hits)

            if name == "record_note":
                await self.graph.add_text_episode(
                    customer_id=self.customer_id,
                    name=args["title"],
                    content=args["content"],
                    source_description="agent_chat",
                )
                return "Note recorded."

            if name == "record_data":
                await self.graph.add_structured_episode(
                    customer_id=self.customer_id,
                    name=args["title"],
                    payload=args["payload"],
                    source_description="agent_chat",
                )
                return "Data recorded."

            return f"ERROR: unknown tool '{name}'"
        except Exception as exc:  # surface to the LLM rather than crashing the loop
            logger.exception("Tool %s failed", name)
            return f"ERROR: {type(exc).__name__}: {exc}"
