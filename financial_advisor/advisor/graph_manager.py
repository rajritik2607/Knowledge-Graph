"""Thin wrapper around Graphiti for the financial-advisor domain.

`FinancialGraphManager` owns the Graphiti client lifecycle and exposes the
small set of operations the agent actually needs:

  * ingest a free-form text episode (statement, chat note, life event)
  * ingest a structured JSON episode (transaction list, account snapshot)
  * hybrid-search the graph (semantic + BM25 + graph-traversal)
  * pull a customer-centric summary as compact context for the LLM
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional

from graphiti_core import Graphiti
from graphiti_core.nodes import EpisodeType

from .schemas import EDGE_TYPE_MAP, EDGE_TYPES, ENTITY_TYPES

logger = logging.getLogger(__name__)


@dataclass
class SearchHit:
    """Flattened representation of a Graphiti search result for prompt context."""

    fact: str
    source_node: Optional[str]
    target_node: Optional[str]
    valid_at: Optional[datetime]
    invalid_at: Optional[datetime]

    def to_line(self) -> str:
        when = self.valid_at.isoformat() if self.valid_at else "?"
        edge = f"{self.source_node or '?'} -> {self.target_node or '?'}"
        return f"[{when}] {edge}: {self.fact}"


class FinancialGraphManager:
    """Stateful Graphiti client tailored to financial-advisor data."""

    def __init__(
        self,
        neo4j_uri: Optional[str] = None,
        neo4j_user: Optional[str] = None,
        neo4j_password: Optional[str] = None,
    ) -> None:
        self._graphiti: Optional[Graphiti] = None
        self._uri = neo4j_uri or os.getenv("NEO4J_URI", "bolt://localhost:7687")
        self._user = neo4j_user or os.getenv("NEO4J_USERNAME", "neo4j")
        self._password = neo4j_password or os.getenv("NEO4J_PASSWORD", "neo4j")

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    async def connect(self) -> None:
        if self._graphiti is not None:
            return
        self._graphiti = Graphiti(self._uri, self._user, self._password)
        # Idempotent — safe to call on every startup.
        await self._graphiti.build_indices_and_constraints()
        logger.info("Connected to Graphiti at %s", self._uri)

    async def close(self) -> None:
        if self._graphiti is not None:
            await self._graphiti.close()
            self._graphiti = None

    @property
    def client(self) -> Graphiti:
        if self._graphiti is None:
            raise RuntimeError("FinancialGraphManager.connect() must be called first")
        return self._graphiti

    # ------------------------------------------------------------------
    # Ingestion
    # ------------------------------------------------------------------
    async def add_text_episode(
        self,
        *,
        customer_id: str,
        name: str,
        content: str,
        source_description: str = "advisor_note",
        reference_time: Optional[datetime] = None,
    ) -> None:
        """Ingest unstructured text (chat message, statement summary, life update)."""
        await self.client.add_episode(
            name=name,
            episode_body=content,
            source=EpisodeType.text,
            source_description=source_description,
            reference_time=reference_time or datetime.now(timezone.utc),
            group_id=customer_id,
            entity_types=ENTITY_TYPES,
            edge_types=EDGE_TYPES,
            edge_type_map=EDGE_TYPE_MAP,
        )

    async def add_structured_episode(
        self,
        *,
        customer_id: str,
        name: str,
        payload: dict[str, Any] | list[Any],
        source_description: str = "data_import",
        reference_time: Optional[datetime] = None,
    ) -> None:
        """Ingest structured JSON data (transaction batch, account snapshot)."""
        await self.client.add_episode(
            name=name,
            episode_body=json.dumps(payload, default=str),
            source=EpisodeType.json,
            source_description=source_description,
            reference_time=reference_time or datetime.now(timezone.utc),
            group_id=customer_id,
            entity_types=ENTITY_TYPES,
            edge_types=EDGE_TYPES,
            edge_type_map=EDGE_TYPE_MAP,
        )

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------
    async def search(
        self,
        query: str,
        *,
        customer_id: Optional[str] = None,
        limit: int = 10,
    ) -> list[SearchHit]:
        """Hybrid search over edges (facts). Scoped to a customer when given."""
        group_ids = [customer_id] if customer_id else None
        results = await self.client.search(query=query, group_ids=group_ids, num_results=limit)

        hits: list[SearchHit] = []
        for edge in results:
            hits.append(
                SearchHit(
                    fact=getattr(edge, "fact", str(edge)),
                    source_node=getattr(edge, "source_node_uuid", None),
                    target_node=getattr(edge, "target_node_uuid", None),
                    valid_at=getattr(edge, "valid_at", None),
                    invalid_at=getattr(edge, "invalid_at", None),
                )
            )
        return hits

    async def customer_snapshot(self, customer_id: str, limit: int = 25) -> str:
        """Compact bullet-list of the most relevant facts for a customer.

        Used to prime the agent's system prompt with durable context so it
        doesn't have to re-search for basics on every turn.
        """
        hits = await self.search(
            "customer profile income accounts goals risks holdings recent transactions",
            customer_id=customer_id,
            limit=limit,
        )
        if not hits:
            return "(no facts on file yet)"
        return "\n".join(f"- {h.to_line()}" for h in hits)
