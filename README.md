# Paper Assistant: Turkish Q&A over AI papers with cited sources

**English** · [Türkçe](README.tr.md)

A retrieval-augmented generation (RAG) assistant that answers **Turkish** questions about 18
open-access AI papers (in English). The model is instructed to cite the **paper, page and
section** after every claim, and every cited label is checked against the chunks that were
actually retrieved (a label that was not in the context is flagged). If the answer is not in
the papers, it says so: "Dokümanda bulamadım."

The focus is on retrieval and evaluation rather than model size: a small local model
(Qwen3 4B Instruct, via Ollama on a laptop) with hybrid search, query translation and a
measured evaluation set. Every number below comes from a real run: result files in
[`docs/benchmarks/`](docs/benchmarks/), except one-off diagnostic probes, whose numbers are
recorded in the decision log [`docs/DECISIONS.md`](docs/DECISIONS.md) with the
reasoning behind each choice (Turkish original: [`docs/DECISIONS.tr.md`](docs/DECISIONS.tr.md)). An English summary of the design decisions is in
[`docs/DESIGN.md`](docs/DESIGN.md).

![Web UI: a Turkish question answered with a cited source; each source opens the chunk given to the model and the PDF at that page](docs/images/ui.png)

## How it works

```mermaid
flowchart LR
    subgraph ingest["Ingest (offline)"]
        pdf["18 PDFs<br/>(CC BY 4.0, arXiv)"] --> docling["Docling<br/>text, tables, figure captions"]
        docling --> chunks["1,676 chunks<br/>page + section metadata"]
        chunks --> e5["multilingual-e5-small"] --> qdrant[("Qdrant")]
        chunks --> bm25[("BM25<br/>in memory")]
    end
    subgraph query["Question (online)"]
        q["Turkish question"] --> tc["truecase names<br/>qlora → QLoRA"]
        tc --> tr["LLM: translate<br/>TR → EN"]
        tc --> d1["dense search<br/>(TR)"]
        tr --> d2["dense search<br/>(EN)"]
        tr --> b["BM25<br/>(EN)"]
        d1 & d2 & b --> rrf["RRF fusion<br/>20 per branch → top 10"]
        rrf --> llm["LLM: answer in Turkish from the top 5<br/>with [paper, p., §] citations"]
        llm --> refused{"refused on<br/>the 1st try?"}
        refused -- "yes: once more<br/>with the top 10" --> llm
        refused -- no --> check["citation check<br/>(labels must be in the context)"]
    end
    qdrant -.-> d1 & d2
    bm25 -.-> b
```

- **Hybrid search, three branches:** dense search with the Turkish question and with its
  English translation, BM25 with the translation; ranks fused with Reciprocal Rank Fusion
  (no score normalization needed). BM25 needs the translation (Turkish words do not match
  English text); the Turkish dense branch keeps working when the translation is wrong.
- **Answer flow as a LangGraph graph** ([`app/graph.py`](app/graph.py)): the model answers
  from the top 5 chunks; if it refuses, it gets one more try with the top 10. The branch is
  a deterministic check of the answer, not an LLM decision, and runs at most once. Extra
  context goes only to questions that need it, so the others stay exactly as before.
- **Chunking** keeps tables whole or split by rows with their header, figure captions as
  their own chunks, and every chunk under "paper title > section".
- **Two-layer evaluation:** a fast retrieval eval without an LLM (in CI, with a quality
  gate) and a full eval of the answers with RAGAS and a local judge model.
- **Serving:** FastAPI (`/ask`, `/health`), a Streamlit page, Docker Compose, optional
  tracing in a self-hosted Langfuse.

## Results

Eval set: 49 Turkish questions (15 single-page, 10 table, 8 figure, 8 two-paper comparison,
8 not answerable from the papers), each labeled by how it is worded: with the paper's own
terms (`term`), in other words (`paraphrase`), or needing a calculation or combination
(`inference`). 20 were checked by hand; 29 were drafted by an LLM and verified
automatically by verbatim evidence quotes from the cited pages
([D35](docs/DECISIONS.md)). Setup: 18 papers, 1,676 chunks, MacBook Air M4 (16 GB).

**Retrieval** (41 answerable questions, all with evidence quotes; multilingual-e5-small,
20 results per branch; 1,676 chunks after the table chunking change of 2026-12-03, [D57](docs/DECISIONS.md)):

| Retriever | Recall@5 (page) | Recall@10 | MRR | Evidence recall@5 (chunk) | R@5 `term` | R@5 `paraphrase` | R@5 `inference` |
|---|---|---|---|---|---|---|---|
| Dense, Turkish query | 0.610 | 0.732 | 0.487 | 0.386 | 0.625 | 0.571 | 0.636 |
| BM25, English query | 0.695 | 0.829 | **0.563** | 0.362 | **0.844** | 0.643 | 0.545 |
| Dense TR + BM25 EN | 0.768 | 0.866 | 0.510 | 0.520 | 0.719 | 0.893 | 0.682 |
| **Dense TR + dense EN + BM25 EN (default)** | **0.829** | **0.866** | 0.543 | **0.642** | 0.781 | **0.964** | **0.727** |

Page-level recall counts a hit when any chunk from the right page is retrieved; evidence
recall asks whether the sentence or table row the answer needs actually reaches the model.
Until 2026-12-02 only the 25 LLM-drafted questions had evidence quotes (default: 0.707);
the 16 hand-checked ones got them too, and they are harder at chunk level ([D51](docs/DECISIONS.md)).
Split tables used to repeat their full caption and header in every piece, leaving room for
one row (Self-RAG's Table 2 became 22 near-identical chunks); repeating only the caption's
title raised the default's evidence recall@5 from 0.593 to 0.642 (tables 0.65 → 0.75).
The answer tables below were measured before this change (1,734 chunks); with it, the
default graph scored 33/41 by the judge, but the one new "correct" answer has a wrong number,
so by reading it is unchanged ([D57](docs/DECISIONS.md)).

**Answers** (Qwen3 4B Instruct, one answer from 5 chunks, i.e. the chain without the retry
below; judge: Gemma 3 12B, local):

| | Dense TR + BM25 EN | **Default retriever** |
|---|---|---|
| Refuses when the answer is not in the papers | 8/8 | 8/8 |
| Correct (RAGAS answer accuracy ≥ 0.5 vs. the expected answer) | 26/41 | **29/41** |
| Answer accuracy, mean | 0.433 | **0.470** |
| Faithfulness (claims supported by the context) | 0.910 | — (measured for the graph, below) |
| Answer relevancy | 0.877 | — (measured for the graph, below) |
| Latency per question, median (translation + search + answer) | 10.1 s | 9.9 s |

The judge agreed with hand labels on 37 of 41 answers (the Dense TR + BM25 EN run, [D40](docs/DECISIONS.md)).

**Small vs. larger model** (same retrieval and the same 5 chunks for both, translation fixed to
Qwen3 4B; judge Gemma 3 12B; [D48](docs/DECISIONS.md)):

| | Qwen3 4B Instruct | Qwen2.5 14B Instruct |
|---|---|---|
| Correct, all (answer accuracy ≥ 0.5, one judge error corrected by hand) | 29/41 | **33/41** |
| Tables | 3/10 | **8/10** |
| Questions needing a calculation or combination (`inference`) | 6/11 | **11/11** |
| Single-page questions | **15/15** | 13/15 |
| Refuses when the answer is not in the papers | 8/8 | 8/8 |
| Answer decoding speed (Ollama, M4) | 22.8 tokens/s | 7.1 tokens/s |
| Memory (Ollama) | 3.2 GB | 9 GB |

With good retrieval the 4B model is enough for single-page and paraphrased questions; the
14B model is much better at reading tables and combining numbers, but on a 16 GB laptop it
does not fit next to Docker and is ~3× slower. Both run free, locally; a commercial API was
not measured.

**Where do the errors come from?** An oracle run puts the chunks holding each question's
evidence quotes first in the context (filled up to 5 with the normal results), so only
"is the evidence there" changes (`ANSWER_FLOW=chain uv run python -m eval.run --answers --oracle`; [D51](docs/DECISIONS.md)):

| Qwen3 4B Instruct | Real retrieval | Evidence guaranteed (oracle) |
|---|---|---|
| Correct (answer accuracy ≥ 0.5) | 29/41 | **35/41** |
| Tables | 3/10 | **7/10** |
| Figures | 4/8 | **7/8** |

Of the 12 wrong answers, 7 were retrieval misses (correct once the evidence was given),
3 were the model's (evidence in context, still wrong) and 2 both. With perfect retrieval the
4B model would beat the 14B model on today's retrieval (33/41): here, better search pays
more than a 3.5× larger model. Most remaining model errors are needless refusals ("not in the
documents" with the evidence in context). Single run, one judge.

**One more try on refusal (LangGraph, default)** — same retrieval, prompt and model; only
refused questions get a second answer with 10 chunks (`ANSWER_FLOW=graph`; [D56](docs/DECISIONS.md)):

| Qwen3 4B Instruct | One answer, 5 chunks (chain) | **Retry on refusal (graph)** |
|---|---|---|
| Correct (answer accuracy ≥ 0.5) | 29/41 | **32/41** |
| Figures / tables | 4/8 · 3/10 | **6/8 · 4/10** |
| Refuses when the answer is not in the papers | 8/8 | 8/8 |
| Answers citing a label that was not in the context | 0 | 0 |
| Questions that got a second try | — | 19/49 |
| Latency per question, median / p95 | 9.9 / 22.4 s | 12.0 / 29.8 s |

No question was lost: the 30 answered on the first try are the same as the chain's. Of the
3 gains, 2 are clearly right on reading and 1 is borderline (a garbled number); one more
second-try answer is wrong and counted as such. All 8 unanswerable questions went to the
second try and were still refused. Single run, one judge.

**Faithfulness of the current default** (graph, 1,676 chunks, all three RAGAS measures;
[D58](docs/DECISIONS.md)): faithfulness **0.955** on the 35 answers that are not refusals,
answer relevancy 0.883, answer accuracy 33/41. Four of the five answers below 1.0 do contain a
claim that is not in the context (a wrong table value, two papers mixed up); one of them had
passed answer accuracy, so the two measures complement each other. Scoring the same answers
twice gave the same answer accuracy on 41 of 41 questions: the judge is deterministic, and the
±1-question swings between runs come from small changes in the answers.

**Measured and dropped** (each idea was tested before it was kept):

| Idea | Result | |
|---|---|---|
| 8 chunks for every question | 30/41 vs 29/41 (within noise), 2 invented labels, +15% latency | [D52](docs/DECISIONS.md) |
| Cross-encoder reranker, re-measured on 41 questions | evidence recall@5 0.593 → 0.589 / 0.598 | [D52](docs/DECISIONS.md) |
| Prompt allowing arithmetic, narrower refusal rule | 29/41 → 29/41, 1 invented label | [D53](docs/DECISIONS.md) |
| More weight for BM25 in RRF (×1.5, ×2, ×3) | evidence recall@5 0.593 → 0.520 / 0.520 / 0.480 | [D54](docs/DECISIONS.md) |
| Per-paper search for comparisons, with a perfect (oracle) router | evidence recall@5 0.417 → 0.375; LLM-written sub-queries 0.292 (one-off probe, 8 questions) | [D55](docs/DECISIONS.md) |

The last row is why the graph has no router: its upper bound, measured before building it,
was below the baseline.

**Findings**
- **Query translation is what makes BM25 work** on Turkish questions over English papers
  (MRR 0.485 → 0.646 in an early 20-question run, [D32](docs/DECISIONS.md)).
- **Page-level recall is optimistic.** Tables are split into row groups; the right page can
  arrive without the needed row ([D36](docs/DECISIONS.md), [D37](docs/DECISIONS.md)).
- **Better retrieval did not always mean better answers.** A cross-encoder reranker raised
  MRR but not the number of correct answers, so it is off by default ([D33](docs/DECISIONS.md)).
- **Faithfulness is not correctness:** an answer that reads the wrong table row is fully
  faithful and still wrong; a reference-based score catches it ([D39](docs/DECISIONS.md), [D40](docs/DECISIONS.md)).
- **Decisions were re-measured as the eval set grew:** a retriever rejected on 20 questions
  and 5 papers became the default on 49 questions and 18 papers ([D46](docs/DECISIONS.md)).
- **Robust to how names are typed:** with all questions in lowercase ("qlora", "ares"), evidence
  recall@5 (on the 25 questions that then had evidence quotes) fell from 0.707 to 0.493, mostly because the translator no longer recognized the
  names. Restoring their usual spelling from a corpus-derived vocabulary (truecasing) brings it
  back to 0.707 ([D47](docs/DECISIONS.md); `uv run python -m eval.robustness`).
- **The 4B model's limit is wording, not instructions:** questions that name things
  differently from the paper ("the smallest model" for `mE5small`) are refused even with the
  table in context; a clearer prompt did not help, the 14B model answers them ([D53](docs/DECISIONS.md)).
- **Main remaining weakness:** reading tables with a 4B model, even when the right rows are
  in the context; a 14B model fixes most of it (tables 3/10 → 8/10) but does not fit this
  laptop well ([D38](docs/DECISIONS.md), [D48](docs/DECISIONS.md)).
- **Measure on a quiet machine:** Docker Desktop keeps its 8 GB reserved even with no
  container running; with it open, model timings were swap-bound. Speed runs now record
  swap activity ([D48](docs/DECISIONS.md)).

## Tech stack

| Area | Tools |
|---|---|
| Language / API | Python 3.11+ (developed on 3.12), FastAPI, Pydantic |
| LLM orchestration | LangChain (chains, retrievers), LangGraph (answer flow with a retry on refusal) |
| LLM serving | Any OpenAI-compatible API, set in `.env`. Used and measured: Ollama (local). vLLM and commercial APIs need no code change but were not run |
| Retrieval | Qdrant, BM25, Hugging Face `sentence-transformers` (embeddings, reranker) |
| Evaluation | RAGAS + custom Recall@k / MRR |
| Observability | Langfuse |
| Tool protocol | MCP server (official Python SDK): the search as a tool for any MCP client |
| UI / Infra | Streamlit, Docker Compose, GitHub Actions |

## Quickstart

Prerequisites: [uv](https://docs.astral.sh/uv/), [Ollama](https://ollama.com/) and Docker (for Qdrant).

```bash
# 1. Install dependencies into a local virtual environment (.venv)
uv sync

# 2. Create your local settings file (never committed)
cp .env.example .env

# 3. Start the model server (in a separate terminal) and download a model
ollama serve
ollama pull qwen3:4b-instruct

# 4. Check the LLM connection
uv run python -m app.llm "Merhaba, kendini tanıtır mısın?"

# 5. Download the papers listed in data/SOURCES.md (licenses are re-checked)
uv run python -m ingest.download

# 6. Parse PDFs with Docling into data/parsed/ (first run downloads layout models)
uv run python -m ingest.parse

# 7. Split parsed elements into retrieval chunks (data/chunks.jsonl)
uv run python -m ingest.chunk

# 8. Start the Qdrant vector database (dashboard: http://localhost:6333/dashboard)
docker compose -f infra/docker-compose.yml up -d qdrant

# 9. Embed the chunks and write them to Qdrant (first run downloads the embedding model)
uv run python -m ingest.index

# 10. Fast eval: retrieval metrics (Recall@k, MRR) on the eval set, no LLM call
uv run python -m eval.run --fast

# 11. Ask a question: answer in Turkish with [paper, page, section] citations
uv run python -m app.ask "Ragas bir RAG sistemini hangi boyutlarda değerlendirir?"
```

Fast-eval results are saved to `docs/benchmarks/fast_eval/` with the model, hardware and git commit.

The model server is configured only through environment variables (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`). Any OpenAI-compatible server can be used by editing `.env`, without code changes; only Ollama was used in this project.

## HTTP API

```bash
uv run uvicorn app.api:app --port 8000   # Qdrant and the LLM server must be running
```

- `POST /ask` with `{"question": "..."}` returns the answer, its kind (answer / partial /
  refusal), the English query, the cited sources (label, paper, pages, section, text), any
  cited label that was not in the context, and `attempts` (2 when the answer came from the
  second try with more chunks).
- `GET /health` checks the vector index (`{"status": "ok", "chunks": 1676}`).
- Interactive documentation: http://localhost:8000/docs

The answer flow is set by `ANSWER_FLOW`: `graph` (default, one more try on refusal) or
`chain` (one answer). The same setting drives the CLI and the answer eval.

```bash
curl -s -X POST localhost:8000/ask -H 'Content-Type: application/json' \
  -d '{"question": "QLoRA hangi üç yenilikle bellek tasarrufu sağlıyor?"}'
```

## Web UI (Streamlit)

```bash
uv run uvicorn app.api:app --port 8000          # 1. the API (see above)
uv run --group ui streamlit run ui/app.py       # 2. the page: http://localhost:8501
```

Ask in Turkish; the answer comes with a badge (cited answer / partial / not found), a
warning for any cited label that was not in the context, a note when the answer came from
the second try, and the sources: each one opens
the chunk given to the model and links to the paper's PDF at the cited page. The page is a
thin client of the API (`API_URL`, default `http://localhost:8000`) and loads no model.

## MCP server (search as a tool for other LLM apps)

The hybrid search is also exposed as an [MCP](https://modelcontextprotocol.io) server, so
any MCP client (an agent, an IDE, a desktop chat app) can search the papers and cite them.
The server has no LLM of its own for answering: it returns cited passages and the client's
model writes the answer. Only the TR → EN query translation calls the configured LLM.

| Exposed | What it returns |
|---|---|
| tool `search(question, k=5)` | the question (truecased), its English query, and the `k` best passages (label like `[qlora, s.4, §3]`, paper, pages, section, text, PDF link), best first |
| resource `papers://list` | the 18 papers: short name, title, arXiv id, link |

```bash
uv run python -m app.mcp_server     # stdio server: a client starts it as a subprocess
```

Qdrant and the LLM server must be running. The embedding model loads on the first search
(~12 s on an Apple M4), later searches take under a second. To try it by hand, open the
[MCP Inspector](https://github.com/modelcontextprotocol/inspector) (needs Node.js):

```bash
npx @modelcontextprotocol/inspector uv run python -m app.mcp_server   # browser UI
# or without a browser:
npx @modelcontextprotocol/inspector --cli uv run python -m app.mcp_server \
  --method tools/call --tool-name search --tool-arg "question=Self-RAG hangi yansıtma tokenlarını kullanıyor?"
```

`uv run mcp dev app/mcp_server.py` does not work here: it loads the file by path, so the
`app` package is not importable.

**Claude Desktop:** add the server to `~/Library/Application Support/Claude/claude_desktop_config.json`
(macOS), then quit the app completely (⌘Q) and reopen it. Use absolute paths: apps started
from the Dock do not see your shell's `PATH`, and the project must be the working directory.

```json
{
  "mcpServers": {
    "paper-assistant": {
      "command": "/opt/homebrew/bin/uv",
      "args": ["--directory", "/path/to/repo", "run", "python", "-m", "app.mcp_server"]
    }
  }
}
```

![Claude Desktop calls the paper-assistant search tool over MCP and answers in Turkish with [paper, page, section] citations](docs/images/claude_desktop_mcp.png)

Checked by hand: asked in Turkish how QLoRA reduces memory, Claude read `papers://list`,
called `search` and answered with citations such as `[qlora, s.5, §3 ...]`; every claim was
found on the cited page. The answer quality there is Claude's, not the measured
Qwen3 4B results above. Questions and retrieved passages are sent to the client's model
provider. Server logs: `~/Library/Logs/Claude/mcp-server-paper-assistant.log`.

## Run with Docker

Qdrant, the API and the web UI in containers; the LLM runs natively (Ollama on a Mac uses
the GPU; Docker Desktop on macOS cannot give containers a GPU):

```bash
ollama serve                                               # the LLM, on the host
docker compose -f infra/docker-compose.yml up -d --build   # Qdrant + API + UI
# UI http://localhost:8501 · API http://localhost:8000/docs
```

The index must exist (`uv run python -m ingest.index`, see Quickstart); `data/` is mounted
read-only into the API container, and the embedding model is downloaded once into a volume.

| Profile | What it adds | When | Tested |
|---|---|---|---|
| _(none)_ | Qdrant, API, UI | default; LLM on the host (`host.docker.internal`) | yes (Mac) |
| `dev` | Ollama in a container | Linux / Windows: `DOCKER_LLM_BASE_URL=http://ollama:11434/v1 ... --profile dev up -d` | no |
| `gpu` | vLLM on an NVIDIA GPU | Linux / WSL 2: `DOCKER_LLM_BASE_URL=http://vllm:8000/v1 LLM_MODEL=<model> ... --profile gpu up -d` | no |
| `obs` | Langfuse | `infra/docker-compose.obs.yml` (see Tracing) | yes (Mac) |

The `dev` and `gpu` profiles are written for machines this project was not run on; image
tags and architectures were checked, the services themselves were not started.

Stop: `docker compose -f infra/docker-compose.yml down`. If Langfuse is running too, this
prints "Network infra_default Resource is still in use" (both files share the `infra`
network, so the API can send traces); to stop everything, pass both files:
`docker compose -f infra/docker-compose.yml -f infra/docker-compose.obs.yml --profile obs down`.

Images: API ~2.2 GB (CPU-only PyTorch), UI ~0.9 GB (no PyTorch); arm64 is built on a Mac,
amd64 in CI. Set a disk limit in Docker Desktop (Settings → Resources) and clean the build
cache now and then (`docker builder prune`).

## Tracing (optional, Langfuse)

Every question can be traced step by step (translation, each retriever branch, fusion,
prompt, LLM calls, with timings and token counts) in a self-hosted Langfuse:

```bash
uv run python infra/make_secrets.py   # once: local secrets + LANGFUSE_* keys in .env
docker compose -f infra/docker-compose.yml -f infra/docker-compose.obs.yml --profile obs up -d
# UI: http://localhost:3000 (login in infra/.env)
```

Without `LANGFUSE_*` keys in `.env`, nothing is sent and the code runs unchanged.
The stack (web, worker, Postgres, ClickHouse, Redis, MinIO) uses about 3 GB of memory.

## Development

```bash
uv run pytest                                      # tests
uv run ruff check . && uv run ruff format --check .  # lint + format check
```

## Project layout

```
app/        # retrieval (dense, BM25, fusion, reranker), translation, answer chain and graph, API, MCP server, tracing
ingest/     # data pipeline: download, parse (Docling), chunk, index (Qdrant)
eval/       # eval set, metrics, fast / answer / full (RAGAS) evals, evidence checks
ui/         # Streamlit page (a client of the API)
infra/      # Dockerfile, docker-compose (Qdrant, API, UI; dev/gpu profiles; Langfuse)
data/       # SOURCES.md with attribution; PDFs, chunks and indexes stay local
docs/       # DESIGN.md (design summary), DECISIONS.md / DECISIONS.tr.md (decision log, EN / TR), benchmarks/, images/
tests/      # pytest suite (runs in CI with fakes: no LLM, no Qdrant)
.github/    # CI: lint + tests, fast eval with a quality gate, Docker builds (amd64)
```

## Data and licensing

The code is under the [MIT License](LICENSE). The papers are not: they keep their own
license, CC BY 4.0. Only papers under CC BY 4.0 are used; authors, links and the modifications made are listed in [`data/SOURCES.md`](data/SOURCES.md). Raw PDFs and indexes are not stored in this repository; scripts to download and process them are. CI gets the chunk file from a GitHub Release asset ([D42](docs/DECISIONS.md)).
