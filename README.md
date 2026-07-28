# Knowledge Graph

A collection of Jupyter notebooks and supporting data for building, querying, and exploring Knowledge Graphs backed by **Neo4j AuraDB**, with LangChain for orchestration and OpenAI-compatible embeddings for vector search.

---

## Contents

```
knowledge_graphs/
├── test_kg.ipynb              ← Connectivity test + movie graph seed
├── sec_filling.ipynb          ← SEC Form 10-K → Neo4j knowledge graph
├── 0000950170-23-027948.json  ← SEC Form 10-K filing (JSON, structured)
├── form13.csv                 ← Form 13 institutional holdings data
└── financial_advisor/         ← LangChain agent that queries the graph
    └── README.md              ← See sub-project README for details
```

---

## Notebooks

### `test_kg.ipynb` — Neo4j connectivity + movie graph

A "hello world" for the Neo4j setup:

1. Connects to a Neo4j AuraDB instance via the HTTP Query API.
2. Creates uniqueness constraints for `Movie`, `Person`, and `Genre` nodes.
3. Seeds a small movie dataset (Matrix, Inception, Interstellar, …).
4. Creates a **vector index** on `Movie.taglineEmbedding` (1536-dim, cosine similarity).
5. Provides a reusable `query_neo4j(statement, parameters)` helper used in subsequent work.

### `sec_filling.ipynb` — SEC Form 10-K → Knowledge Graph

Builds a vector-searchable knowledge graph from a real SEC Form 10-K filing:

1. Loads `0000950170-23-027948.json` (structured 10-K JSON).
2. Splits `item1`, `item1a`, `item7`, `item7a` sections into overlapping text chunks (2 000 chars, 200 overlap) using LangChain's `RecursiveCharacterTextSplitter`.
3. Merges each chunk as a `Chunk` node in Neo4j (idempotent `MERGE` on `chunkId`).
4. Creates a vector index (`form_10k_chunks`) on `Chunk.textEmbedding`.
5. Generates embeddings via an OpenAI-compatible gateway and stores them on each node.
6. Enables semantic retrieval with `RetrievalQAWithSourcesChain`.

---

## Prerequisites

- Python 3.10+
- A [Neo4j AuraDB](https://neo4j.com/cloud/aura/) free instance
- An OpenAI-compatible embeddings endpoint (or OpenAI directly)
- Jupyter Lab / Notebook

Install dependencies:

```bash
pip install langchain langchain-community langchain-openai neo4j python-dotenv
```

---

## Configuration

Create a `.env` file in this directory (already listed in `.gitignore`):

```env
NEO4J_URI=neo4j+s://<your-aura-instance>.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=<your-password>
NEO4J_DATABASE=<your-database>

# OpenAI-compatible gateway
OPENAI_API_KEY=sk-...
OPENAI_API_BASE=https://your-gateway.example.com

# Optional: separate embeddings endpoint
EMBED_API_KEY=sk-...
EMBED_API_BASE=https://your-embeddings-gateway.example.com
```

---

## Data

| File | Description |
|------|-------------|
| `0000950170-23-027948.json` | SEC Form 10-K filing in structured JSON format. Keys include `item1` (Business), `item1a` (Risk Factors), `item7` (MD&A), `item7a` (Market Risk). |
| `form13.csv` | Form 13 institutional investment holdings data for graph enrichment. |

---

## Related sub-project

See [`financial_advisor/`](financial_advisor/README.md) for an agentic financial advisor that queries this knowledge graph using LangChain tools.
