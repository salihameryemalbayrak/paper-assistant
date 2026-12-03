# Design decisions

**English** · [Türkçe](DECISIONS.tr.md)

This is the English translation of [`DECISIONS.tr.md`](DECISIONS.tr.md), the project's decision log.
The numbers (D1, D2, …), tables and measurements are the same in both files; if they ever
differ, the Turkish file is the original. A shorter overview is in [`DESIGN.md`](DESIGN.md).
Question ids (q01–q49) refer to `eval/dataset.jsonl`; the questions themselves are in Turkish.

For each decision:
- **Decision:** what we chose
- **Alternatives:** what we considered
- **Why:** why this choice
- **Summary:** a one-sentence summary

For decisions based on measurements, the numbers are given together with the hardware and the model name.

---

## Phase 0 — Skeleton

### D1. Orchestration: LangChain (not LlamaIndex, not framework-free)
- **Decision:** LangChain for LLM calls, prompt templates and retrievers. LangGraph later for the agentic flow.
- **Alternatives:**
  - **LlamaIndex:** focused on RAG, provides most of the indexing pipeline ready-made.
  - **Framework-free:** the `openai` SDK + my own code.
- **Why:**
  - LangChain and LangGraph are the most widely used LLM frameworks.
  - LangGraph has become the standard for agentic flows and works naturally with LangChain.
  - LlamaIndex does the same job; using both would raise the question "why both?".
  - Writing without a framework would be more instructive, but experience with a widely used framework would be missing. To keep the learning side, the rule is: whenever we use a ready-made component (e.g. a retriever that does RRF), we also explain what it does inside.
- **Summary:** "I chose LangChain for its ecosystem and its fit with LangGraph, but I know what the ready-made components do inside; for example, I verified RRF in the hybrid search by hand."

### D2. Model server: an OpenAI-compatible API abstraction
- **Decision:** The code speaks only the OpenAI API format (`ChatOpenAI`). The address, model and key come from environment variables (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`).
- **Alternatives:**
  - A separate client for each provider (Ollama's own library, vLLM's own library, …).
  - LangChain's provider-specific classes (e.g. `ChatOllama`).
- **Why:**
  - Ollama, vLLM and most commercial providers offer an OpenAI-compatible endpoint (`/v1/chat/completions`).
  - With one client, Ollama on a Mac, vLLM on a GPU and a commercial API for comparison can all be used **without code changes**, only by changing `.env`.
  - The model comparison (Phase 9) is fair: same code, only a different model.
- **Summary:** "I made the model server an environment variable; the same code runs on Ollama, vLLM and a commercial API, so a model comparison is a single-variable experiment."

### D3. Package management: `uv` + `pyproject.toml` + `uv.lock`
- **Decision:** Dependencies in `pyproject.toml`, exact versions in `uv.lock`. Installation with `uv sync`.
- **Alternatives:** `pip` + `requirements.txt`, Poetry, conda.
- **Why:**
  - `pyproject.toml` is today's standard Python project file.
  - `uv.lock` also pins the dependencies' dependencies. Exactly the same environment is installed on Mac, Windows and CI.
  - `uv` is very fast and manages the Python version itself.
  - Pinning versions matters especially for fast-changing libraries such as LangChain.
- **Summary:** "I locked the dependencies with uv; CI and other machines get the same environment, so there is no 'it worked on my machine' problem."

### D4. Python 3.12
- **Decision:** `.python-version` = 3.12 (even though 3.14 is installed on the machine).
- **Why:** Heavy libraries such as PyTorch, PDF parsers and OCR usually support the newest Python version late. 3.12 is both modern and widely supported. `uv` installs 3.12 separately without touching the system Python.

### D5. Settings: `pydantic-settings`
- **Decision:** All settings in one `Settings` class (`app/config.py`), read from environment variables and `.env`.
- **Alternatives:** Scattered `os.environ[...]` calls in the code.
- **Why:**
  - Types are checked: a wrong value is caught with a clear error when the program starts.
  - If a required setting is missing, the program stops immediately.
  - The API key is a `SecretStr`, so it does not leak into logs.
  - All settings are in one place.

### D6. Text normalization: NFC (not NFKC) + Turkish lowercasing
- **Decision:** `normalize_text()` applies NFC and fixes PDF artifacts (ligatures, invisible characters) by hand. `turkish_lower()` converts I→ı and İ→i correctly.
- **Alternative:** NFKC, which expands ligatures by itself.
- **Why:**
  - NFKC also changes characters that carry meaning in papers (`x²` → `x2`). NFC only merges different encodings of the same letter (`s` + cedilla → `ş`).
  - Python's `lower()` is language-independent: `"I".lower()` → `"i"` (in Turkish it should be `"ı"`), and `"İ".lower()` → `"i̇"` (two characters).
- **Summary:** "In text from PDFs the same letter can arrive as different bytes; I merged these with NFC. I did not use NFKC because it breaks formulas."

### D7. Cost: everything free by default
- **Decision:** The project can be completed without any paid service. A commercial API, a rented GPU and a paid judge model are optional only.
- **Why:** So that anyone can reproduce the project for free. This also fits the design principle: a small local model + good search.

---

## Phase 1 — Data

### D8. Corpus topic: papers on RAG, search and LLMs
- **Decision:** The first 5 papers: Ragas, Self-RAG, M3-Embedding (bge-m3), E5, QLoRA.
- **Why:**
  - They are the papers of the techniques the project uses. Writing the eval questions, I learn their content.
  - Their structures differ: short (Ragas, 8 pages) and long (Self-RAG, 30 pages), table-heavy (bge-m3, QLoRA), figure-heavy (Self-RAG).
  - bge-m3 and E5 are on the same topic: a natural pair for "two-paper comparison" questions.
- **Limit:** *Attention Is All You Need*, BERT and the original RAG paper are under arXiv's default license; they could not be used.

### D9. License: only CC BY / CC0, checked automatically
- **Decision:** The download script re-checks each paper's license through arXiv's OAI-PMH interface; it does not download papers that are not on the allow list.
- **Alternative:** Looking up the license by hand and writing it into a table.
- **Why:**
  - "Open access" and "open license" are not the same. arXiv's default license (`nonexclusive-distrib`) does not allow redistribution.
  - The license is checked in code so that there is no human error.
  - CC BY-SA and CC BY-NC are excluded too: SA requires derivative work to be shared under the same license; NC requires non-commercial use. I did not want that uncertainty in this project.
  - 9 of 18 candidates turned out to be CC BY 4.0.

### D10. Version pinning (arXiv `v2` and the like)
- **Decision:** Every paper is written with its version in `SOURCES.md` (`2309.15217v2`).
- **Why:** The eval set says "the answer is on page 7". If the authors upload a new version, the pages shift and the eval breaks silently. Same idea as `uv.lock`: reproducibility.

### D11. The standard library (`urllib`) for downloading
- **Decision:** No new dependency was added.
- **Why:** `httpx` is in `.venv`, but it came as an indirect dependency of `langchain-openai`. Secretly depending on a package that is not listed in `pyproject.toml` breaks the code when that package is removed. The standard library is enough for a simple GET request.

---

## Phase 2 — Eval set

### D12. Eval first: writing the questions before the system
- **Decision:** 20 questions were written while there was no search system, and checked against the PDFs by hand.
- **Why:** If the questions are written after the system is built, one unknowingly picks questions the system answers well. First the definition of "good", then the system.

### D13. Defining the right result as (paper, page)
- **Decision:** A search result counts as a "hit" if it comes from the expected page of the expected paper. Chunk ids are not used.
- **Alternative:** A chunk-level label such as "the right answer is in chunk #142".
- **Why:** We will change the chunk size many times. Chunk ids change each time and the eval set would be thrown away. The page, however, is fixed (together with version pinning, see D10).
- **Known limitation:** One source page is kept for each fact. If the fact also appears on another page (e.g. q06: p.1 and p.2), the system can count as "missed" even when it finds the right information. If this causes problems in the measurements, an "any of these pages is enough" option will be added to the schema.

### D14. Metrics: Recall@k and MRR (written by hand)
- **Recall@k:** How many of the expected sources are in the top k results? Comparison questions have two sources; if one is found, 0.5.
- **MRR:** The reciprocal of the rank of the first correct result (1st, 1/2, 1/3 …), averaged over the questions. Recall asks "did it find it?", MRR asks "how high did it find it?". Since only the first few results go to the LLM, the rank matters.
- **Why no library:** To know the definition of the metrics exactly and to be able to show the formula clearly.
- "Not in the document" questions are not part of these metrics (there is no page to find); in Phase 7 they will be measured with a "correct refusal rate".

### D15. Question types and trap questions
- **Distribution:** 6 single-page, 4 table, 3 figure, 3 comparison, 4 "not in the document". Results are reported separately per type (for findings like "we are bad at table questions").
- **Traps:**
  - In q17 the paper has close but different information (training time is there, cost is not).
  - In q20 the answer is in the model's memory (bge-m3's vector size, from the model card) but not in the paper. Also, "1024" appears in the paper with another meaning (input length).
  - In these questions the system should say "Dokümanda bulamadım" ("I could not find it in the document"); even a correct number counts as an error if it has no source.
- **Lesson:** I first checked "not in the document" with a text search, and the search tool silently missed "1024". Checking by hand caught this error. A claim of "absent" is harder to verify than a claim of "present".

---

## Phase 3 — Ingest

### D16. PDF parser: Docling (not PyMuPDF)
- **Decision:** Docling 2.152. Measurement: `docs/benchmarks/parser_comparison.md` (MacBook Air M4, 5 papers, 99 pages).
- **Measurements:**

  | | PyMuPDF 2.1 | Docling 2.152 |
  |---|---|---|
  | Time (99 pages) | ~12 s | ~72 s |
  | 5 expected headings | 4/5 | 5/5 |
  | 4 table rows from the eval | 0/4 | 4/4 |
  | Caption detection | no | yes |
  | OCR | needs Tesseract separately | built in |
  | License | AGPL-3.0 | MIT |

- **Why:**
  - PyMuPDF finds the tables but garbles their content: it merges rows, reads `55.8` as `558` and a separate `.`. Table questions cannot be answered with this output.
  - In PyMuPDF, headings come from the PDF's bookmarks; for Ragas, which has no bookmarks, 0 headings came out. Docling recognizes headings from the page layout.
  - Docling's slowness is a one-time cost (ingest runs once).
- **Cost:** ~1 GB of installation and model cache with PyTorch.
- **Summary:** "I measured the two parsers on the table rows my eval set relies on. PyMuPDF extracted none of the four tables correctly and lost decimal points. Docling is 6× slower but extracted all four correctly. Since ingest runs once, I chose correctness."
- **Bug caught during the measurement:** In the first run Docling also seemed to miss q08. The bug was in my check rule (it assumed "13B" had to be a cell on its own; the cell was "Our SELF-RAG 13B"). Measurement code needs testing too.

### D17. Splitting ingest into two steps: parse and chunk
- **Decision:** `ingest/parse.py` (Docling) converts the PDF into our simple element format (`ingest/elements.py`) and saves it as `data/parsed/<paper>.jsonl`. Chunking will be a separate step that reads these files.
- **Why:**
  - We will change the chunk settings many times. Parsing takes ~70 s, chunking under a second. The parse result is saved once and chunking can be rerun as often as needed.
  - The chunking code does not depend on Docling; its tests run without Docling.
  - If Docling is ever replaced, only the parse step is affected.

### D18. Dependency group: `ingest`
- **Decision:** Docling is in a separate `ingest` group. Locally it is installed by default (`[tool.uv] default-groups`); in CI it is skipped (`uv sync --no-group ingest` and `uv run --no-sync`).
- **Why:** On Linux, PyTorch downloads several GB together with GPU libraries; waiting for this on every push would slow CI down. Tests that need Docling are skipped in CI with `pytest.importorskip`.
- **Trap:** `uv run` syncs the environment to the default groups before running; without `--no-sync` in CI, Docling would be installed anyway.

### D19. Content dropped during parsing
- **Page headers/footers** (repeated on every page: "Preprint.", the arXiv stamp): noise in search.
- **References:** Lines such as "BERT: Pre-training of…" look relevant to many questions but answer none. The **appendices after the references are kept** (important tables of QLoRA and Self-RAG are there).
- **The separate copy of table captions:** Docling already adds the caption to the beginning of the table's Markdown; if the separate caption element were kept too, 48 of 71 captions would be indexed twice. Figure captions stay as separate elements (a figure has no text other than its caption).

### D20. Chunking rules
- **Size:** Target ~300, maximum 400 **real tokens** (counted with the embedding model's tokenizer, see D24). The models read at most 512 tokens; the margin is for the prefix (`passage: `), the "title > section" line and special tokens. Alternatives such as 200 and 500 will be tried with the eval.
  - Measured data (5 papers): median paragraph 44 words (needs merging), largest table 738 words (needs splitting).
- **Problems of very small and very large chunks:** A small chunk loses context ("it outperforms BM25": who is "it"?). A large chunk's embedding is the average of many topics and resembles none of them clearly; irrelevant text also goes to the LLM ("lost in the middle").
- **Boundaries:** A chunk **starts** within one section and one page. Paragraphs are not split; a paragraph over 400 tokens is split at sentence boundaries (LangChain `RecursiveCharacterTextSplitter`, `keep_separator="end"`).
- **Tables:** One chunk. Above 400 they are split into row groups, and the caption and header row are added to every piece again. Otherwise it is impossible to know which column the numbers in a row such as `| tr | 45.8 | … | 75.6 |` belong to.
- **Contextual chunk header:** The search text (`search_text`) starts with "paper title > section"; the `text` that goes to the LLM and the user stays original. Example: the paragraph on e5 p.3, "we end up with ∼270M text pairs", mentions neither "E5" nor "CCPairs"; without the header BM25 cannot find it.
- **Overlap:** None, because the text is cut at paragraph boundaries. Only when a long paragraph is split is there a 30-token overlap.
- **Result (with the real tokenizer):** 469 chunks (297 text, 142 table pieces, 30 figures). Median 227 tokens. 22 table pieces exceed 400 (at most 457): these are wide tables in which even a single row is ~250–330 tokens. Caption + header + one row cannot be split; all stayed under 512, so they were accepted.

### D21. Coverage check: did chunking lose answers?
- **Check:** For each of the 16 eval questions that have an answer, is the answer's key phrase in a chunk that covers the expected page? This is the upper bound search can reach: no search can find an answer lost in chunking.
- **First result: 12/16.** There were two causes:
  1. **Paragraphs split at a page end (q01, q16):** Docling gives a paragraph's position as more than one page (`[2, 3]`); we only used the first. Fix: elements and chunks carry a `pages` list; in the eval a chunk counts as a hit if the expected page is in this list. The source can then be shown as `s.2–3`.
  2. **Text inside figures (q11, q12):** Figures were skipped and only the caption was kept; "summer vacation" is written inside Self-RAG's Figure 1. Fix: with Docling's `traverse_pictures=True` setting the text inside the figure is read; each figure becomes one element, "caption + [Figure text] …". A free interim solution that needs no VLM.
- **Final result: 16/16.**
- **Lesson:** Checking "is the answer in the index?" before building search separates search errors from data preparation errors.
- **Open improvement:** When large figures (Self-RAG Figure 1) are split, the caption is not added to the pieces again; to be decided based on the eval results.

### D22. Vector database: a Qdrant server (Docker)
- **Decision:** Qdrant runs as a separate server in Docker (`infra/docker-compose.yml`). The data is in the `data/qdrant/` folder (not in git); the index stays even if the container is deleted. Ports are open only on `127.0.0.1`.
- **Alternatives:**
  - Qdrant's embedded mode (`QdrantClient(path=...)`): needs no Docker, but does not show the client–server setup of real use and has no web dashboard. Can be used in tests.
  - Chroma, FAISS: FAISS is a library, not a database (no payload/filters). Chroma is also common; I chose Qdrant for filtering, hybrid (dense + sparse) search support and the dashboard.
- **Version trap:** `langchain-qdrant` 1.2.0 requires `qdrant-client<1.16`. The client guarantees compatibility only when it differs from the server by at most one minor version. So the Docker image is not the latest 1.20 but **v1.15.5**, which fits the client. When the LangChain integration is updated, both are upgraded together.
- **Concepts:** An *embedding* turns text into a vector that represents its meaning; *cosine similarity* looks at the direction of two vectors. Qdrant finds the nearest vectors not by comparing them one by one but with an **HNSW** graph index (approximate nearest neighbor). A *payload* (chunk text, paper, page, section) is stored next to each vector.
- **One collection per model:** e5-small produces 384-dimensional vectors, bge-m3 1024-dimensional; they cannot be mixed in one collection.

### D23. CPU-only PyTorch on Linux
- **Problem:** sentence-transformers requires PyTorch and is now a main dependency (embeddings are needed at query time too). On Linux, torch from PyPI comes with several GB of CUDA libraries; CI and Docker images would download this every time.
- **Decision:** In `pyproject.toml`, with `[tool.uv.sources]`, torch is installed from PyTorch's CPU index (`download.pytorch.org/whl/cpu`) **only on Linux**. macOS keeps using the PyPI build (on Apple Silicon it can already use the GPU through MPS). `uv.lock` keeps both versions with platform markers (`2.15.0` and `2.15.0+cpu`).
- **Detail:** In uv, `sources` only apply to direct dependencies; so `torch` was added to the list explicitly. `explicit = true` makes sure only torch is taken from this index.
- **Windows (RTX 3050 Ti):** If GPU torch is wanted there, it can be added with a separate marker. Not needed for now; the embedding models are fast enough on CPU.

### D24. Token counting: the real tokenizer, not an estimate
- **Finding:** At the first indexing, the check in `ingest/index.py` showed that **29 of 362 chunks exceeded the model's 512-token limit**. sentence-transformers **truncates long text without an error**: the bottom rows of tables never reached the embedding and became invisible to search.
- **Why:** Chunking had used a "words × 1.3" estimate. The real/estimate ratio (median): text 1.32 (estimate correct), figures 1.56, **tables 1.77**. Tables are full of numbers and symbols: "0.71" is one word but three tokens (`0`, `.`, `71`); `|` is a separate token. Docling's table alignment spaces were not the culprit: removing them gained only 2% (measured).
- **Decision:** Chunking counts with the embedding model's tokenizer (`tokenizer_counter`). The counting function is passed to `chunk_paper` as a parameter; tests run with the word estimate without downloading a tokenizer.
- **Model dependence:** multilingual-e5-small and bge-m3 use the same XLM-RoBERTa tokenizer (exactly the same tokens on the same text, verified). So the choice of model does not change the chunks.
- **Safety net:** On every run, `ingest/index.py` measures the real length including the prefix and prints the number of chunks over the limit. After the fix: **0** (longest 491).
- **Lesson:** Silent errors are the most dangerous; assumptions (the 1.3 ratio) must be measured per type of data.

### D25. The retriever concept and the choice of embedding model (baseline)
- **What a retriever is:** In LangChain, the contract "take a question → return a ranked list of `Document`s" (`retriever.invoke(question)`). `store.as_retriever(search_kwargs={"k": 10})` does this inside: it turns the question into an embedding (with the `"query: "` prefix for e5), asks Qdrant for the 10 nearest vectors and builds `Document`s from the payload. The eval code and the answer chain only know this interface; in Phase 5 a BM25/hybrid retriever can be plugged in without code changes.
- **Measurement:** `uv run python -m eval.run --fast [--model ...]`. 16 answerable questions, dense search only, Turkish query (no translation), top_k=10. Apple M4, 2026-11-24. Raw results: `docs/benchmarks/fast_eval/*.json` (including the rank per question).

| Model | Recall@1 | Recall@3 | Recall@5 | Recall@10 | MRR | Query latency (median) | Indexing (469 chunks) | Size |
|---|---|---|---|---|---|---|---|---|
| multilingual-e5-small | 0.375 | 0.531 | 0.594 | **0.750** | **0.509** | **22 ms** | **11 s** | ~0.5 GB |
| bge-m3 | 0.312 | 0.594 | 0.625 | **0.750** | 0.477 | 43 ms | 303 s | ~2.3 GB |

- **Interpretation:** With 16 questions, a single question changes Recall by 0.0625; the differences are at this level, so they are **not significant**. Per question, the models miss different questions (e5: q01, q12, q13; bge-m3: q11, q13, q15). This shows how noisy averages are on a small eval set.
- **Decision:** Default model **multilingual-e5-small**. Equal accuracy, 2× faster queries, ~27× faster indexing and a 4.5× smaller model. To be measured again when the eval set reaches 40–60 questions (Phase 7).
- **Weak points (the target of Phases 5–6):**
  - **Figure questions** (e5 Recall@10: 0.33): figure chunks are short, scattered texts.
  - **Comparison questions**: chunks from both papers are needed; a single Turkish query usually leans towards one paper.
  - **Table questions** are good (1.0): phrases such as "Table 6" in the question match the table caption.
- **Known limitation:** The result files carry a `-dirty` mark in the `git_commit` field, because they were produced before the code was committed.

### D26. The answer chain (LCEL) and prompt design
- **What LCEL is:** All LangChain components are *Runnables*: `invoke(input) → output`. The `|` operator connects one component's output to the next (like a Unix pipe): `prompt | llm | StrOutputParser()`. Thanks to the shared interface, `stream`, `batch` and Langfuse tracing come for free; changing the retriever is one line.
- **Chain:** `RunnableParallel(docs=retriever, question=RunnablePassthrough()).assign(answer=…)`.
  - `RunnableParallel` sends the same question to two branches: one goes through the retriever, `RunnablePassthrough` carries the question as is → `{"docs", "question"}`.
  - `.assign(answer=…)` adds the answer to this dictionary; the documents are not lost. So the sources in the answer can be compared with the chunks that were really retrieved.
  - Alternative: LangChain's ready-made `create_retrieval_chain` helper. Not used: it does the same thing hidden; the explicit version is both instructive and easy to change.
- **Context format:** Each chunk is given under a `[short_name, s.X, §Y]` label **with its original text** (`text`, not `search_text`; see D20). The section number if there is one (`§3.2`), otherwise its name (`§Abstract`); a two-page chunk is `s.2–3`.
- **Prompt rules:** only the context; after every claim copy the label exactly; if there is no answer, only "Dokümanda bulamadım."; the answer in Turkish, quotes and terms in their original language. The instructions are in English: small models follow English instructions more consistently.
- **Why the "not found" rule:** Without the rule, the model answers a question that is not in the context from its own knowledge (or by making things up); the reliability of a cited assistant rests exactly on this boundary. The 4 "not in the document" questions in the eval measure this.
- **Citation check:** `check_citations` compares the labels in the answer with the labels given in the context; a label not in the context = an invented source. For now a CLI warning; in Phase 7 it becomes a metric.
- **Context size:** The top 5 chunks (~1,200 tokens). In the fast eval Recall@5 = 0.59: for some questions the right chunk does not enter the context. The reranker (Phase 6) targets this.

### D27. LLM: qwen3:4b-instruct instead of qwen3:4b
- **Finding (Apple M4, Ollama 0.40.18):** qwen3:4b is a "hybrid" model: with the same weights it can run in "thinking" and "non-thinking" modes. In the default mode, "what is 2+2?" took **2,892 tokens of hidden thinking, 88 s**; the answer was one word. Even with the `/no_think` suffix, 637 tokens, 18 s.
- **Attempts to turn it off** (through the OpenAI-compatible API):
  - `think: false`: ignored (2,591 tokens, 99 s).
  - `reasoning_effort: "none"`: the thinking did not go to a separate field but was written **into the answer** ("Okay, so the user is asking…").
  - Result: not reliable; the time also varies between 10 and 99 s depending on the question.
- **Decision:** The instruction-only version of the same family, **qwen3:4b-instruct** (Qwen3-4B-Instruct-2507, 2.5 GB). No code change; only the `LLM_MODEL` environment variable (a benefit of the model server rule).
- **Why it is enough for RAG:** Here the model does not reason; it summarizes the given context and cites sources. A thinking mode is not worth the latency for this job. A comparison with a "thinking" model could be added to the Phase 9 matrix.

### D28. The first end-to-end result and the lesson "right page ≠ right chunk"
- **Measurement:** `uv run python -m eval.run --answers`. qwen3:4b-instruct (Ollama, Apple M4), e5-small, dense only, Turkish query, 5 chunks of context. Result file: `docs/benchmarks/answers/2026-11-24_qwen3_4b_instruct.json`.

| Measure | Result |
|---|---|
| Correct refusal ("not in the document" questions) | **4/4** |
| Invented citation label | **0** |
| Answer without a citation label | **0** |
| Wrong refusal (answerable questions) | 6/16 |
| Time per question (median) | 5.9 s |

- **The cause of the wrong refusals is search, not the model:**
  - q11, q13, q15: the expected page is not in the top 5 chunks. With no answer in the context, saying "not found" is **the right behavior**.
  - q08, q09: the expected page is in the context, but **the wrong chunk**. The numbers are in the table chunk (self_rag-0059, bge_m3-0049); what was retrieved are paragraphs on the same page that describe the table. The model refused instead of making up a number: the desired behavior.
  - q02: the retrieved chunk describes what happens after training; the data collection method is in the neighboring chunk.
- **Lesson: page-level Recall is optimistic.** The eval is defined at page level (D12): any chunk on the same page counts as a hit. When a table and the paragraph describing it are on the same page, the metric says "found" while the model cannot see the answer. Page level is still the right choice (the eval set does not break when chunking changes), but this limit must be known when interpreting it. A possible extra measure: whether the chunk containing the answer's key phrase was retrieved (the search version of the coverage check in D21).
- **The target of the next phases:** Table and figure chunks are found by exact word matches ("Table 2", "PopQA", "Recall@100", "Figure 1"). This is exactly the problem BM25 and English query translation (Phase 5) are expected to solve. To be measured again with the same 20 questions.
- **Observation:** In q12 the answer is correct, but instead of the expected Figure 1 (p.1) the "Ethics Consideration" paragraph on p.9 was shown as the source. The label is in the context (not invented), but it is not the actual source. Faithfulness does not measure this; source accuracy will be handled separately in Phase 7.

### D29. BM25: our own retriever class, EnsembleRetriever for fusion
- **Decision:** For BM25, our own `BM25Retriever` class in `app/bm25.py` (LangChain `BaseRetriever` interface, scoring with `rank-bm25`). Fusing the result lists with RRF via LangChain's `EnsembleRetriever` (Phase 5c).
- **Why not the ready-made BM25Retriever:** It is in the `langchain-community` package, which shows a "sunset" (maintenance ending) warning. Also, its default tokenizer is `text.split()`: "BM25," and "bm25" count as different words.
- **What EnsembleRetriever does and does not do:** It does not search itself; it collects the lists of the given retrievers, gives each chunk a score of `weight / (60 + rank)` and sums them, and deduplicates the same chunk by `id_key`. It needs a BM25 retriever; it does not replace one. It runs the retrievers in order and gives all of them the same input (verified in the source code).
- **Tokenizer:** lowercase; `recall@100`, `55.8`, `bge-m3` stay whole; punctuation is dropped; scikit-learn's English stopword list. No stemming; could be tried separately.
  - Why stopwords are needed: "what/does/how" are rare in paper text, so their idf came out high (3–4) and steered BM25 to irrelevant paragraphs. Removing them moved q09's answer chunk from rank 48 to 11 in a test query.
  - Turkish trap: lowercasing uses the English rule (`turkish_lower` would turn "IDF" into "ıdf"). But Python's `"İ".lower()` gives `i` + a combining dot (U+0307) and splits the word; so `İ → i` is converted first. Pinned with a test.
- **BM25 formula (rank-bm25, k1=1.5, b=0.75):** `Σ idf(w) · f·(k1+1) / (f + k1·(1 − b + b·|D|/avg_length))`, `idf = ln((N − n + 0.5)/(n + 0.5))`. k1 is saturation (repeats of the same word are rewarded less), b is the length correction.
  - The Okapi limit: a word that appears in more than half of the chunks has idf ≤ 0. Such words alone do not produce a match; in very small corpora (tests) they give unexpected empty results.
  - Chunks with a score of 0 are not returned: dense always returns k results, BM25 should not; otherwise RRF hands out rank points to irrelevant chunks.
- **Index:** In memory, built at startup from `data/chunks.jsonl` (469 chunks, milliseconds). The same `search_text` as dense is indexed; the same chunk carries the same `chunk_id` in both lists.
- **Alternative: Qdrant's own hybrid search** (fastembed `Qdrant/bm25` sparse vectors + RRF on the server). This is the path to scale (millions of documents, a persistent index). Traps examined:
  1. `langchain-qdrant` creates the collection without `modifier=IDF`: without IDF it becomes a word count and silently gives bad results.
  2. The hybrid mode gives dense and sparse search the same query; for our TR/EN design a custom query would have to be written with `qdrant-client`.
  3. The fastembed tokenizer splits `55.8` into `55` and `8`, and `Recall@100` into `recal` and `100` (it does have stemming).

### D30. The first measurement of BM25 with a Turkish query: it complements dense
- **Measurement:** `uv run python -m eval.run --fast --retriever bm25`. No translation, Turkish query. Apple M4.

| Retriever | Recall@1 | Recall@5 | Recall@10 | MRR | Latency |
|---|---|---|---|---|---|
| dense (e5-small) | 0.375 | 0.594 | 0.750 | 0.509 | 22 ms |
| BM25 | 0.375 | 0.562 | 0.750 | 0.485 | 0.4 ms |

- **Unexpected result:** A Turkish query was thought never to match English text with BM25. It does, because the questions are full of English terms: "Ragas", "Self-RAG", "PopQA", "MKQA", "M3-Embedding", "faithfulness", "QLoRA". These are exactly the rare, specific words BM25 is strong at.
- **Complementing each other:** BM25 finds q01, q12, q13, which dense misses in the top 10, at ranks 4, 1, 1; dense finds q05, q11, q15, which BM25 misses, at ranks 2, 6, 9. At least one of the two finds **16/16** questions in the top 10. A strong case for fusing them with RRF (5c).
  - What BM25 misses are term-free questions worded fully in Turkish (q05: "which prefix to tell the query from the passage"; q11: the "summer vacation" example). What dense misses are those with proper names/figure numbers.
- **Eval set warning:** The density of English terms in the questions may be making things easy for BM25. Real users also use English terms in AI topics, but when the eval set is extended (Phase 7), term-free, natural Turkish questions should be added too. The contribution of translation (5b) should show most on such questions.

### D31. Hybrid search (dense + BM25, RRF): first measurement
- **Setup:** `app/retrieval.py`. `EnsembleRetriever(retrievers=[dense, bm25], weights=[0.5, 0.5], c=60, id_key="chunk_id")`; each of the two lists returns k results, the fused list is cut to the top k. The retriever is chosen in `.env`: `RETRIEVER=dense|bm25|hybrid`.
- **RRF example:** A chunk ranked 2nd in both lists: `0.5/62 + 0.5/62 = 0.0161`. One ranked 1st in only one list: `0.5/61 = 0.0082`. RRF rewards **agreement**: a chunk both methods like beats the champion of a single method.
- **Fast eval (Turkish query, no translation, Apple M4):**

| Retriever | Recall@1 | Recall@3 | Recall@5 | Recall@10 | MRR |
|---|---|---|---|---|---|
| dense | 0.375 | 0.531 | 0.594 | 0.750 | **0.509** |
| BM25 | 0.375 | 0.500 | 0.562 | 0.750 | 0.485 |
| hybrid | 0.375 | 0.469 | **0.625** | **0.812** | 0.487 |

- **Answer eval (qwen3:4b-instruct, 5 chunks of context):**

| | dense | hybrid |
|---|---|---|
| Correct refusal | 4/4 | 4/4 |
| Full answer (16 answerable questions) | 10 | 9 |
| Partial answer (content + "not found") | 0 | 2 (q14, q16) |
| Refusal | 6 | 5 |
| Invalid citation label | 0 | 1 (q14: the model wrote `bge_m-3` instead of `bge_m3`) |

- **Interpretation:** Hybrid brings more right pages into the top 10 (Recall@10 +0.06), but in the top 5 the difference is small and does not show in answer quality. Because RRF rewards agreement, chunks found by only one method (q11: dense only, rank 6) fall back; the upper bound "one of the two finds 16/16" cannot be reached.
- **Decision:** The default retriever stays **dense** for now (no measured improvement). Hybrid's real value is expected together with a reranker (Phase 6): the reranker reorders the top 10–20 candidates, so the breadth of the candidate pool (Recall@10/20) matters; hybrid increases exactly that.
- **Two measurement bugs fixed:**
  1. The "refusal" count checked whether "Dokümanda bulamadım." appeared in the answer. The model sometimes first gives a partial answer and then adds this sentence at the end; these were counted as refusals. Now there are three kinds: `answer`, `partial`, `refusal`. The summaries of the two saved results were recomputed from the stored answers without rerunning the LLM.
  2. The citation label normalization turned every hyphen into an en dash (`bge_m-3` → `bge_m–3`); now it is applied only to page ranges.
  3. (Process) The `--answers` result file name did not contain the retriever; the hybrid result overwrote the dense result. The dense result was restored from git, and the retriever was added to the file name.
- **Model error seen (not caught by the counts):** In comparison questions, the 4B model mixes up the information of the two papers (q14: attributes M3's [CLS] method to E5; q16: attributes QLoRA's findings to Ragas). The label is valid, the claim is wrong. RAGAS faithfulness should catch this (Phase 7); a larger-model comparison in Phase 9.

### D32. TR→EN query translation and the default retriever: dense(TR) + BM25(EN)
- **Translation chain:** `app/translate.py`, with LCEL `prompt | LLM | text`. Then a cleaning step: the "Translation:" label, quotes and explanation lines are dropped. If the output is empty, the original question is used (search works even if translation fails).
  - **Temperature 0:** At every step the most likely token is chosen. The same question gives the same translation every time; the eval stays reproducible.
  - **Prompt rules:** Technical terms, model/dataset names and numbers stay as they are. "Tablo 6" → "Table 6". A question already in English is not changed. For this, the model is trusted instead of a heuristic "are there Turkish characters" check: the question "E5 modeli neyi ölçer" has no Turkish characters at all.
- **Stored translations for the eval:** `eval/translations.jsonl` (`uv run python -m eval.translations`). The fast eval does not call the LLM; every run uses the same translations, so differences in Recall come from the retriever, not from translation chance.
  - Fields: `en` is the model's raw translation, never changed (this is what the real system will see); `en_fixed` is a human correction; `reviewed`.
  - Safeguards: If the file exists, it is not regenerated without `--force` (so the human review is not deleted). The loader raises a "stale translation" error if the Turkish question was changed later.
  - 20 of 20 questions translated, median 0.83 s (at most 1.69 s), qwen3:4b-instruct, Apple M4.
  - Review findings:
    - **q11 wrong:** "deneme" → "trial" (should be "essay"; "trial" appears 0 times in Self-RAG).
    - **q07, q16:** Turkish "uyum" → "alignment". The Ragas paper says "agreement"; "alignment" appears 0 times. This is not a translation error but a **vocabulary mismatch**: the person asking cannot know which word the paper chose. Not corrected, so as not to make BM25 artificially easier.
- **Design: translate first, then distribute.** The retriever input is a `{"tr": ..., "en": ...}` dictionary. The translation is done once; each branch takes its language with `itemgetter("tr"|"en")`. The variants are kept as a table in the code (`BRANCHES`: variant → list of (language, engine)). If the same engine is used in more than one branch, it is built once and shared.
  - `EnsembleRetriever.invoke` types its input as `str`, but according to its source code (langchain-classic 1.1.0, `rank_fusion`) it passes the input unchanged to each branch. The dictionary input relies on this behavior; pinned with a test (`test_ensemble_passes_a_dict_query_unchanged`). If a new version converts the input, the test breaks.
  - In untranslated variants the query is only `{"tr"}`; the LLM is not called for nothing. If a translated variant cannot find `"en"`, it fails with a `KeyError` instead of silently searching with the Turkish question.
- **Fast eval** (16 answerable questions, e5-small, stored translations, Apple M4; latency excludes translation):

| Variant | Branches | R@1 | R@3 | R@5 | R@10 | MRR | Latency |
|---|---|---|---|---|---|---|---|
| dense | dense(TR) | 0.375 | 0.531 | 0.594 | 0.750 | 0.509 | 22 ms |
| bm25 | BM25(TR) | 0.375 | 0.500 | 0.562 | 0.750 | 0.485 | 0.6 ms |
| hybrid | dense(TR) + BM25(TR) | 0.375 | 0.469 | 0.625 | 0.812 | 0.487 | 21 ms |
| dense_en | dense(EN) | 0.312 | 0.562 | 0.688 | 0.844 | 0.492 | 19 ms |
| bm25_en | BM25(EN) | **0.469** | 0.656 | 0.750 | **0.906** | **0.646** | 0.5 ms |
| dense_tr_en | dense(TR) + dense(EN) | 0.438 | 0.562 | 0.656 | 0.812 | 0.552 | 43 ms |
| hybrid_en | dense(TR) + dense(EN) + BM25(EN) | 0.375 | 0.656 | 0.719 | 0.844 | 0.556 | 44 ms |
| **dense_tr_bm25_en** | dense(TR) + BM25(EN) | 0.375 | **0.719** | **0.781** | 0.844 | 0.563 | 22 ms |

  - After the refactor, the three old variants gave exactly the same numbers as the day before: the new structure did not change behavior.
- **Finding 1: translation helps BM25 the most.** MRR 0.485 → 0.646. No question is left unfound in the top 10. Word matching works when the question is asked in the paper's language; the reason for the language strategy in CLAUDE.md was confirmed by measurement.
- **Finding 2: a wrong prediction.** I predicted that the "trial" error in q11 would break BM25; bm25_en found q11 at rank 1. The other words in the query (Self-RAG, Figure 1, vacation, prompt) made up for the one-word error. BM25 looks at the sum of the words, not at a single word.
- **Finding 3: number of branches = number of votes.** hybrid_en is worse than bm25_en. With three equally weighted branches, dense effectively gets 2/3 of the votes. In q13 BM25(EN) finds the right chunk at rank 1, and neither dense branch finds it:
  - Right chunk (1st in BM25 only): `1/3 · 1/61 = 0.0055`
  - A wrong chunk ranked 5th in both dense lists: `2 · 1/3 · 1/65 = 0.0103`
  - Result: BM25's "I am sure" signal is suppressed (a strong form of D31's "pushing back what only one list found"). The fix is not to try weights but a variant whose rationale is known in advance: **each engine in its best language, one vote each** (dense TR + BM25 EN). q13 was not found in hybrid_en; in this variant it is at rank 5.
  - Tuning the weights by trying them on 16 questions was deliberately not done: it would find a setting that fits these questions and fails on new ones (overfitting).
- **Answer eval** (qwen3:4b-instruct, 5 chunks of context, live translation included in the latency, Apple M4):

| | dense | hybrid | bm25_en | **dense_tr_bm25_en** |
|---|---|---|---|---|
| Correct refusal | 4/4 | 4/4 | 4/4 | 4/4 |
| Full answer (16) | 10 | 9 | 11 | **13** |
| Partial | 0 | 2 | 1 | 0 |
| Refusal | 6 | 5 | 4 | 3 |
| Source in context but refused | — | — | 3 | 2 (q08, q09) |
| Invalid label | 0 | 1 | 0 | 0 |
| Latency (median) | 5.9 s | 5.6 s | 6.5 s | 7.8 s |

  - The dense_tr_bm25_en answers were compared with the expected answers by hand:
    - **10 correct:** q01, q03–q07, q10, q11, q13, q16. q16 mixed up the papers yesterday; now it is correct.
    - **1 incomplete:** q02.
    - **2 wrong:** q12 (one of the three "Multi"s wrong), q14 (does not mention E5's average pooling). These are model errors, not search errors.
  - This hand check was done only for this variant; yesterday's dense answers were not read with the same care. Automatic correctness measurement in Phase 7 (RAGAS).
- **Decision:** Default `RETRIEVER=dense_tr_bm25_en`. The best Recall in the top 5 (0.781) is in this variant; since 5 chunks go to the LLM, this is the most important metric. The number of answers points the same way (10 → 13).
  - **Cost:** ~1.9 s longer per question. ~0.8 s of it comes from translation, the rest from answering more questions (with longer answers).
  - **Limits:**
    - 16 questions are few; most differences are 1–2 questions.
    - The eval set is heavy in English terms, and this makes things easy for BM25 (D30).
    - On meaning questions (q05, q15) dense is still better; that is why the dense branch is kept.
  - To be measured again when the eval set reaches 40–60 questions in Phase 7. The reranker (Phase 6) will be built on this variant's candidate list.
- **Process fix:** When the same variant was run twice on the same day, the result file was overwritten. Now `unique_path` adds `_2`, `_3` if the file exists (CLAUDE.md: an old result is never overwritten).

### D33. Reranker (cross-encoder): search metrics improved, answers did not; off by default
- **Bi-encoder vs cross-encoder:**
  - **Bi-encoder** (dense search, e5): The question and the chunk are turned into vectors separately. Chunk vectors are computed once at ingest; search is fast, but the two texts never "see" each other, and the whole meaning is squeezed into one vector.
  - **Cross-encoder:** The question and the chunk go into the transformer together (`[question] [SEP] [chunk]`). The attention layers compare every word of the question with every word of the chunk, and the model gives a single relevance score. It is more accurate, but nothing can be precomputed: the model runs from scratch for every (question, chunk) pair.
- **Why two stages:** Passing all 469 chunks through a cross-encoder means 469 model runs per question. So fast search first brings 20 candidates (what matters is Recall: is the right chunk among the 20?), then the cross-encoder ranks only these 20 candidates (what matters is getting the right chunk into the top k).
- **What was used in LangChain** (checked in the langchain-classic source code):
  - `CrossEncoderReranker`: builds a `(question, page_content)` pair for each candidate, scores them with `model.score(pairs)`, sorts from high to low and returns the top `top_n`. Used.
  - The model wrapper `HuggingFaceCrossEncoder` exists only in `langchain-community` (not used, D29). So our own wrapper was written with the `langchain_core.cross_encoders.BaseCrossEncoder` interface (`app/rerank.py`, with sentence-transformers' `CrossEncoder` inside).
  - `ContextualCompressionRetriever` was not used: it gives the same query to both the retriever and the reranker. Our query is a `{"tr","en"}` dictionary, while the reranker needs text in one language. Instead, 3 lines of LCEL: fetch the candidates, rerank with `query[language]`.
  - Scores may be passed through a sigmoid or be raw logits; the ranking does not change, because the sigmoid is a monotonically increasing function.
- **The two rerankers compared** (information from Hugging Face):
  - `bge_m3`: `BAAI/bge-reranker-v2-m3`, with the Turkish question. 568M parameters, multilingual, Apache-2.0, ~2.3 GB.
  - `minilm_en`: `cross-encoder/ms-marco-MiniLM-L6-v2`, with the English translation. 23M parameters, English only, Apache-2.0, ~90 MB.
  - The question this comparison asks: "With translation in place, is a large multilingual reranker needed?"
- **Silent truncation found and fixed:**
  - MiniLM's maximum length is 512 tokens. Together with the longest question, **94 of 142 table chunks** exceeded this limit (longest pair 1538 tokens); the model would have scored the tables without ever seeing their bottom rows.
  - Why: Docling's aligned Markdown tables (`|----------|`). BERT's WordPiece tokenizer counts every hyphen as a separate token; e5's SentencePiece tokenizer merges runs of hyphens. We had tuned the chunk size to e5 (D24); **the token limit is model-specific.**
  - Fix: Table padding is collapsed only in the reranker input (`compact`: runs of more than 3 hyphens → `---`, multiple spaces → one space). The index was not touched. After this, the number of pairs over the limit dropped from 94 to 0 for MiniLM and from 4 to 0 for bge (bge's limit is 8192, so it had no truncation anyway).
  - The wrapper counts pairs over the limit; the count is written to the eval result file (`reranker_counts`). In these runs, 0 of 340 pairs.
- **Fast eval** (16 answerable questions, retriever `dense_tr_bm25_en`, 20 candidates → top 10, Apple M4; bge on MPS in float32):

| Reranker | R@1 | R@3 | R@5 | R@10 | MRR | Latency (excl. translation) |
|---|---|---|---|---|---|---|
| none | 0.375 | 0.719 | 0.781 | 0.844 | 0.563 | 22 ms |
| bge_m3 (TR) | **0.562** | 0.656 | **0.812** | 0.906 | 0.670 | 2695 ms |
| minilm_en (EN) | 0.531 | **0.781** | 0.781 | 0.906 | **0.706** | 140 ms |

  - Both rerankers rescued q01: without a reranker q01 was not in the top 10 but was among the 20 candidates.
  - Their strengths differ: bge put all three figure questions at rank 1; minilm made R@3 = 1.00 on single-page questions.
  - A reranker does not always improve things: bge dropped q05 from rank 2 to 9, minilm dropped q12 from 3 to 6.
- **Answer eval** (qwen3:4b-instruct, 5 chunks of context, live translation; same day, Apple M4):

| | no reranker | bge_m3 | minilm_en |
|---|---|---|---|
| Correct refusal | 4/4 | 4/4 | 4/4 |
| Answered / partial / refused (16) | 13 / 0 / 3 | 10 / 2 / 4 | 12 / 0 / 4 |
| **Correct** (by hand, against the expected answer) | **10** | **10** | **7** |
| Latency (median) | 8.2 s | 12.3 s | 9.8 s |

  - **Reproducibility check:** The run without a reranker was rerun today; 20 of 20 answers were exactly the same as yesterday (temperature 0). Latency rose from 7.8 s to 8.2 s; the comparison uses the same day's number.
  - Correctness was counted by hand, single run. The counts exclude q02 (shallow) and minilm's q16 (ambiguous). Partial answers were counted as correct if their content was right (bge q16).
  - **Gained:** bge fixed q12 (in the baseline one of the three "Multi"s was wrong) and gave a more detailed answer to q02.
  - **Lost:**
    - q05 (bge): The right chunk dropped out of the top 5; the model refused. With no source in the context the behavior is correct; the error is the reranker's.
    - q12 (minilm): The same; the Figure 1 chunk dropped out of the top 5.
    - q11 (both): The source is in the context, but the "how retrieval works" chunks the reranker moved up misled the model. Instead of "it does not retrieve", the model described the retrieval process.
    - q10 (minilm): A wrong number (64.4% instead of 87.0%), from another table row that entered the context.
  - **Latency:** minilm +1.6 s, bge +4.1 s. Of this, 0.14 and 2.7 s are the reranking itself. The cause of the remaining ~1.4 s was not measured; the contexts got ~10% longer (median 4168 → ~4570 characters), and the reranker and Ollama may share the same GPU memory.
- **Why search improved but answers did not:**
  1. 5 chunks go to the LLM; R@5 barely changed (minilm 0.781 → 0.781). The reranker changed the **order within** the top 5; for the LLM the order hardly matters.
  2. The measure is page level (D28): the wrong chunk of the same page counts as a hit too. The reranker moving up chunks that are "on topic but do not contain the answer" does not show in Recall, but shows in the answer (q11).
  3. The 4B model is sensitive to distracting chunks: when every chunk in the context "looks relevant", it can pick the wrong one.
  4. Comparison questions (q14–q16, R@5 0.17–0.33) are not a ranking problem but a diversity problem: a cross-encoder scores each chunk on its own, so the top 5 can come from a single paper. → G1 (LangGraph) document comparison tool.
- **Decision:** Default **`RERANKER=` (off)**. No measured answer gain; minilm lowered correctness, bge adds 4 s. The code and both reranker options stay (`RERANKER=bge_m3|minilm_en`).
  - Of the two rerankers, bge is safer: tied with the baseline in correctness, 3 more correct than minilm. But 19× slower.
  - **Limits:** 16 questions, correctness by hand, single run; most differences are 1–3 questions.
  - **To be measured again:**
    - Phase 7: 40–60 questions, RAGAS faithfulness and a chunk-level relevance measure.
    - Phase 9: a larger LLM. A stronger model may benefit more from a better-ranked context.
  - **Untried ideas:**
    - Reranker + **a 3-chunk context** (minilm R@3 0.781 > baseline 0.719): a shorter prompt might give a faster and less distracted answer.
    - Running bge in float16 (latency).

### D34. Corpus 5 → 18 papers: candidate selection, two ingest fixes and a regression measurement
- **Why the corpus first:** With 5 papers, finding the right chunk was easy and the scores came out optimistic. Also, if papers were added after the eval questions were written, "not in the document" questions could become answerable. So the corpus was grown before the eval set.
- **Candidate selection:**
  - 33 candidates were picked from techniques the project uses or will use; licenses were checked through arXiv OAI-PMH.
  - **13 are CC BY 4.0:** ARES, ColBERTv2, Contriever, Multilingual E5, RAPTOR, GraphRAG, Chain-of-Thought, Self-Consistency, ReAct, Reflexion, Mistral 7B, vLLM, Docling.
  - Rejected:
    - LoRA, DPR, HyDE, Lost in the Middle, Llama 2, MTEB and others: arXiv's default license.
    - BEIR, Sentence-BERT: CC BY-SA.
    - SPLADE: CC BY-NC-SA.
  - The selection criterion is topics that can be paired. The pairs Ragas ↔ ARES, E5 ↔ mE5 ↔ bge-m3 ↔ Contriever ↔ ColBERTv2, CoT ↔ Self-Consistency, ReAct ↔ Reflexion, RAPTOR ↔ GraphRAG are natural for comparison questions, and at the same time realistic distractors for search.
  - Versions were taken from the arXiv API and pinned (the eval page numbers depend on the PDF version).
- **Result:** 18 papers, 1734 chunks (1103 text, 412 table, 219 figure). Parsing the 13 papers with Docling took 2 min 25 s; indexing with e5-small 25 s (Apple M4).
- **Fix 1: author names were taken for section headings.**
  - Docling labeled the author names on the first page as "section header". In ARES, "Matei Zaharia" became a heading in the middle of the Introduction, and the next 8 paragraphs would have been cited as `§Matei Zaharia`. The same happened in Reflexion (5 author names) and Docling ("Version 1.0").
  - Rule (`demote_front_matter_headings`): an unnumbered heading on page 1 counts as a section start only if it is the document title (the first heading), "Abstract" or "Introduction"; others are turned into plain text and the sections are recomputed.
  - 8 headings were turned into text (3 papers). No element changed in the old 5 papers. It is a pure function that does not depend on Docling, so it is tested in CI. `ingest.parse` prints the number of demoted headings.
- **Fix 2: long table captions were repeated in every piece.**
  - The token counter (D24) caught 24 chunks over the 512 limit (the longest 787). All were from ARES tables. The captions are a paragraph long (356 tokens in Table 1); since `split_table` repeated the caption and header row in every piece, even one-row pieces grew to ~770 tokens.
  - Rule: if the caption exceeds half the budget (200 tokens), the full caption is indexed **once** as a separate piece; only its title goes into the row pieces ("Table 1: ARES Ranking ... GPT-3.5 Judge"). Because of the abbreviation "vs.", it is cut at the second colon, not the first period.
  - The threshold was set high on purpose; only 4 ARES tables are affected. Self-RAG Table 2 (145 tokens, the known "near-duplicate pieces" problem) is not affected. This way the 469 chunks of the old 5 papers stayed **exactly the same** (checked), and the regression measurement only measures the corpus growth.
  - **The remaining 4 chunks were accepted:** ARES Table 6 is very wide; its column header row alone is 332 tokens, the `|---|` separator 90 tokens. In these 4 chunks (0.2%) the last ~35 tokens are cut in the index; the text given to the LLM is complete. Collapsing the separators in all tables would fix this, but would also change the old chunks; it should be done with a separate measurement.
- **Regression measurement** (same 20 questions; `dense_tr_bm25_en`; e5-small; qwen3:4b-instruct; Apple M4):

| Variant | R@1 | R@3 | R@5 | R@10 | MRR |
|---|---|---|---|---|---|
| dense | 0.375 → 0.375 | 0.531 → 0.469 | 0.594 → 0.469 | 0.750 → 0.750 | 0.509 → 0.481 |
| bm25_en | 0.469 → 0.594 | 0.656 → 0.719 | 0.750 → 0.750 | 0.906 → 0.750 | 0.646 → 0.693 |
| hybrid_en | 0.375 → 0.375 | 0.656 → 0.656 | 0.719 → 0.656 | 0.844 → 0.812 | 0.556 → 0.537 |
| **dense_tr_bm25_en** | 0.375 → 0.375 | 0.719 → 0.594 | 0.781 → 0.688 | 0.844 → 0.781 | 0.563 → 0.521 |

| Answer eval | 5 papers | 18 papers |
|---|---|---|
| Correct refusal | 4/4 | 4/4 |
| Answered / partial / refused (16) | 13 / 0 / 3 | 10 / 1 / 5 |
| Correct (by hand) | 10 | 9 |
| Latency (median) | 8.2 s | 7.3 s |

- **Interpretation:**
  - **The regression has the expected direction and size:** In the default variant R@5 −0.09 (~1.5 questions out of 16). The 5-paper results were optimistic; seeing this was the point of growing the corpus.
  - **Sibling-paper effect (q05):** mE5 also describes the "query:/passage:" prefixes. Its chunks pushed E5's page 4 out of the context; since the question asks about E5, the model correctly refused. New eval questions should measure this effect deliberately (sibling pairs).
  - **The "absent" questions are still valid:** mE5 chunks entered the context in q19, Mistral's license chunk in q18; the model correctly refused in both.
  - **bm25_en's R@1 rose** (0.469 → 0.594). A possible explanation is that idf depends on the corpus: the discriminative power of the words changed. This is a guess, not measured.
  - **The variant decision (D32) did not change:** on 16 questions the differences are still a few questions; the decision will be made again with a 40–60 question eval set.

### D35. Verifying the eval questions: with evidence, not by hand
- **Situation:** The first 20 questions were verified by hand, looking at the PDF. As the set grew to 40–60 questions, I did not want to check the rest by hand. But Claude writes the drafts; without any check, the eval would accept its mistakes as "the right answer". The system could be counted wrong even when it answers correctly.
- **Options considered:**
  1. **An automatic evidence check.** Chosen.
  2. Evidence check + a hand check of one random question per batch (sampling).
  3. Having a second LLM check it. Rejected: models that can run locally are not more reliable judges than the one writing the drafts; it would also get entangled with the RAGAS judge.
- **How it works:**
  - Every answerable question not verified by hand (`verified: false`) carries, **for each source page**, a quote copied verbatim from that page's parsed text (`evidence`: paper, page, quote; at least 20 characters).
  - "Not in the document" questions carry words that **must not appear at all** in the named document (`absent_terms`).
  - The schema enforces this at load time: an unverified question without evidence cannot be loaded and cannot silently enter the eval.
  - `eval/check_evidence.py` searches for the quotes on the pages and for the absent words in the documents. Case and whitespace differences are ignored; "İ" is first converted to "i" (Python's `lower()` problem, D29).
- **Why compare with Docling's text:** The quotes are compared not with the PDF itself but with the parsed text the system sees. A word Docling misreads appears with the same error in the quote; the eval should measure the information the system can actually reach.
- **The check itself was tested:** On real data, when q21's page was deliberately changed from 2 to 3, a missing quote was reported; when a word that appears in the paper ("sliding window") was added to q30, it was caught too. A check that never fails does not prove it works.
- **What it catches:** a wrong page, a wrong document, an invented or misremembered quote, a "not in the document" question that is actually answerable.
- **What it cannot catch:**
  - A wrong answer derived from a correct quote (e.g. the subtractions in q24 and q25).
  - Ambiguously worded questions.
  - This is a weaker guarantee than checking by hand; it is written into the result files (`verified_by_human`, `verified_by_evidence`).
- **Limit:** The check needs `data/parsed/`, so it does not run in CI (the PDFs are not in git, D9). CI only validates the schema, i.e. that the evidence exists; the local check verifies that the quotes really appear on the pages.
- **Translations:** The translations of the new questions were not checked by hand (`reviewed: false`). The measurement uses the raw translation anyway (D32). Known translation errors:
  - q26: "ilk şekil" (the first figure) was not translated.
  - q30: the sentence is broken in meaning.
  - q32: the direction of the comparison was reversed (pypdfium ↔ Docling's own backend).
  - q37: "poor coverage" was written instead of "space footprint".
  - **q42: an invention instead of a translation.** The model did not translate the question; it wrote a non-existent answer: "ARES evaluates a RAG system by measuring three things: Recall@100, Precision@100, and Retrieval Quality." Since the dense branch works with the Turkish question, the right page still came at rank 2 (the "Turkish branch as insurance" rationale of D32), but terms that are not in the paper went to BM25. A guardrail candidate (G2): is the translation in question form, is its length close to the original?
- **Final state (7b):** 49 questions.
  - By type: 15 single-page, 10 table, 8 figure, 8 comparison, 8 absent.
  - By wording: 22 term, 15 paraphrase, 12 inference.
  - Verification: 20 by hand, 29 by evidence; evidence check 0 errors.
  - Fast eval (`dense_tr_bm25_en`, e5-small, 18 papers, 41 answerable questions):

    | | n | R@5 | MRR |
    |---|---|---|---|
    | All | 41 | 0.671 | 0.491 |
    | `term` | 16 | 0.750 | 0.524 |
    | `paraphrase` | 14 | 0.607 | 0.375 |
    | `inference` | 11 | 0.636 | 0.591 |
    | Figure | 8 | 0.500 | 0.192 (R@1 = 0) |
    | Table | 10 | 1.000 | 0.853 |
    | Comparison | 8 | 0.438 | 0.455 |
- **Label fix:** `eval.check_phrasing` warned "value, vectors" for q34. It was right: "anahtar ve değer vektörleri" (key and value vectors) is the paper's own term; the label was changed from `paraphrase` to `term`. Warnings caused by ordinary words (q21 "store", q22 "limit", q37 "vectors", q38 "stage") were left on purpose. The threshold was not tuned to make the warnings go away.

### D36. The 49-question answer eval (baseline): two different errors in tables
- **Setup:** `dense_tr_bm25_en`, e5-small, 18 papers, no reranker, qwen3:4b-instruct, 5 chunks of context, Apple M4.
- **Automatic counts:**
  - Correct refusal: **8/8**. Including the trap questions: q30 Mistral's training data, q40 GPT-4 in Self-Consistency, q48 running vLLM on Apple, q49 comparing GraphRAG with RAPTOR.
  - Of 41 answerable questions: 30 answers, 2 partial, 9 refusals.
  - Latency (median): 8.5 s.
  - "Invented label" warning on 2 questions (q26, q47); in q47 only the section number differs (§4 instead of §4.2).
- **Reproducibility:** The 20 answers of q01–q20 are exactly the same as in the previous run on the same corpus.
- **Correctness** (by hand, against the expected answer, single run): **24/41** (59%).
  - The old 16 questions: 9 correct.
  - The new 25 questions: 15 correct.
    - Correct: q22, q23, q24, q27, q28, q29, q34, q35, q36, q37, q38, q41, q42, q43, q47.
    - Wrong or refused: q21, q25, q26, q31, q32, q33, q39, q44, q45, q46.
  - The sibling-paper tests passed: in q38 mE5's 1 billion pairs are correct and not mixed up with E5's CCPairs; in q42 ARES's three measures are correct and not mixed up with Ragas.
- **Correct answers by type:**

| Type | Correct | Search R@5 |
|---|---|---|
| Table | **2/10** | **1.000** |
| Figure | 6/8 | 0.500 |

  - In tables, search "finds everything" but the answers are the worst. In figures, search is the weakest but the answers are good: the text paragraphs describing the figure are often enough (q27, q35).
- **Two causes of the table errors** (6 new table questions, checked by whether the evidence quotes were in the context):
  - **A) Chunk-level search (3 questions: q25, q31, q44).** The right page is in the context, but the needed rows are not. The table is split into row groups; in q25 Mistral's row is in the context, but the Llama 2 13B row it must be compared with stayed in another piece. Page-level Recall counts this as a hit; the measured form of D28's "right page ≠ right chunk" warning.
  - **B) The LLM's table reading (3 questions: q32, q33, q45).** The needed rows are in the context, but the model refuses (q32, q45) or reads the wrong row (q33: the SBERT row instead of the BM25 row).
- **Conclusions:**
  1. **The evidence quotes provide a chunk-level measure.** For every question not verified by hand, the sentences containing the answer are known. "How much of the evidence quotes do the retrieved chunks contain?" (evidence recall) can be added to the LLM-free fast eval. This answers the "chunk-level measure" question open since D28.
  2. **Candidate fixes for A:** The header row is already repeated in table pieces. When a piece is retrieved, adding the neighboring pieces of the same table to the context (the "parent document" idea), or not splitting small tables at all, could be tried.
  3. **Candidate fixes for B:** A larger model (Phase 9) or turning the table into "key: value" text row by row. Also a table reading tool in G1.
  4. All should be tried with measurements; the measure (1) first.

### D37. A chunk-level measure (evidence recall) and the difference between the fast eval and the answer chain
- **Measure:** Two measures on the 25 answerable questions that have evidence quotes:
  - `evidence_recall@k`: how many of the question's evidence quotes appear in the text of the top k chunks?
  - `evidence_complete@k`: do all of them appear together?
  - The second is needed for comparison questions and two-row table questions; one piece of the answer is not enough for them.
  - No LLM; added to the fast eval. In the answer eval, `evidence_in_context` is written for every question.
- **Reliability of the measure:** If a quote is split across two chunks, it can never be found. `eval.check_evidence` counts this: 0 quotes are split.
- **Result** (`dense_tr_bm25_en`, e5-small, 18 papers, k=5):

| | Page R@5 (41 questions) | Evidence recall@5 (25) | Evidence complete@5 |
|---|---|---|---|
| All | 0.671 | 0.540 | 0.400 |
| Single page | 0.667 | 0.389 | 0.333 |
| Table | 1.000 | 0.917 | 0.833 |
| Figure | 0.500 | 0.400 | 0.400 |
| Comparison | 0.438 | 0.500 | **0.000** |

  - The two measures are computed on different sets of questions; a direct comparison is approximate.
  - In single-page questions the right page arrives 67% of the time, the sentence containing the answer 39%.
  - In none of the comparison questions do the two papers' evidence enter the top 5 together (the diversity problem, D33).
- **Variant comparison** (evidence recall@5 / complete@5):

| Variant | Recall@5 | Complete@5 | Note |
|---|---|---|---|
| `dense_tr_bm25_en` | 0.540 | 0.400 | |
| `dense` | 0.407 | 0.240 | 0 on figures |
| `bm25_en` | 0.353 | 0.280 | |

  - The advantage of hybrid also holds at chunk level.
- **A measurement inconsistency found:**
  - The fast eval builds the retriever with k=10 (each branch 10 results, RRF, then the top 5 are checked). The answer chain uses k=5 (each branch 5 results).
  - The RRF score depends on whether a chunk is also in the other list; so the two setups' "top 5" differ.
  - Example: the needed rows of q31 and q44 were in the top 5 in the fast eval (1/1, 3/3), but not in the LLM's context in the answer eval (D36).
  - So the R@5 values so far did not measure exactly the 5 chunks given to the LLM. (No difference for single-engine variants; their top 5 is the same.)
- **Proposed fix (to be measured):** Separate the branch depth from k (e.g. each branch 20 results, k after fusion). The fast eval and the answer chain use the same depth, so what is measured equals what the LLM sees. With deep lists, RRF's agreement signal is also stronger.

### D38. Branch depth 20: more evidence reaches the LLM, the number of correct answers did not change
- **Change:** `RETRIEVAL_DEPTH` (default 20). Each branch returns 20 results, RRF fuses them, the result is cut to k. With a reranker on, the depth is at least the number of candidates.
  - Single-branch variants do not change.
  - Result files of multi-branch variants have `_depth20` in their name.
- **Why:** The fast eval (k=10) and the answer chain (k=5) saw a different "top 5" (D37). Now both use the same depth; the fast eval measures the context the LLM sees.
- **Verifying the explanation:** The old setup of the answer chain (k=5, depth 5) was rerun. The rows of q31 and q44 are not in the context; exactly the same as the answer eval in D36.
- **Fast eval** (`dense_tr_bm25_en`, k=10, 41 answerable / 25 questions with evidence):

| Depth | Page R@5 | R@10 | MRR | Evidence recall@5 | Evidence complete@5 |
|---|---|---|---|---|---|
| 10 | 0.671 | 0.768 | 0.491 | 0.540 | 0.400 |
| **20** | 0.768 | 0.866 | 0.509 | **0.587** | **0.440** |
| 50 | 0.780 | 0.878 | 0.520 | 0.533 | 0.360 |

  - Depth 20 was chosen before the measurement. 50 is slightly better at page level but worse at chunk level: deeper lists also bring more noise.
  - Since the fast eval uses k=10, "depth 5" could not be measured (`max(depth, k)`); that comparison was made directly with the answer chain.
- **Answer eval** (qwen3:4b-instruct, 5 chunks of context, Apple M4):

| | Depth 5 (D36) | Depth 20 |
|---|---|---|
| Evidence in the LLM's context: recall / complete | 0.447 / 0.280 | **0.587 / 0.440** |
| Correct refusal | 8/8 | 8/8 |
| Correct answers (by hand) | 24/41 | **24/41** |
| Latency (median) | 8.5 s | 10.1 s |

  - Questions that changed:
    - Gained: q02, q46.
    - Lost: q11, q13 (refuses; in q13 the source dropped out of the context).
  - 29 of the 49 answers changed; 20 stayed the same.
  - The cause of the latency increase was not measured (the context is still 5 chunks).
- **Conclusion: the bottleneck is now the LLM's reading.**
  - q44: All 3 needed rows are in the context, yet the model says "ReAct is better" (27.4 < 29.4).
  - q33: Both rows are in the context, yet the model reads the SBERT row.
  - Improvements on the search side do not show in the answers with the 4B model. A larger model (Phase 9) or turning tables into text row by row (D36) will be measured.
- **Decision:** Depth 20 stays. Reasons:
  1. Measurement accuracy: the fast eval and the LLM's context are the same.
  2. A real gain at chunk level.
  3. No loss in the answers.
- **Side observation:** q01's answer contains a Chinese word ("检索" = retrieval). The Qwen model occasionally leaks Chinese tokens.

### D39. Full eval: RAGAS + a local judge (gemma3:12b); faithfulness is not correctness
- **Choice of judge:** `gemma3:12b` (Ollama, 4-bit, 8.2 GB), temperature 0.
  - Reasons:
    - It fits in the computer's 16 GB of memory.
    - Multilingual: it can compare Turkish answers with an English context.
    - From a different family than the answering model (Qwen): LLM judges tend to favor outputs of their own family (self-preference bias).
    - No "thinking" mode (D27).
  - Rejected: qwen2.5:14b (same family), phi4 (mostly English), mistral-nemo.
  - Candidates and sizes were checked on the Ollama model pages.
- **RAGAS package:** 0.4.4, in a separate `eval` dependency group (CI and the application do not install it). Full eval: `uv run --group eval python -m eval.full <answers file>`.
  - **Dependency cost 1:** RAGAS depends on `langchain-community`. Our code does not import it; it does not go into the application image (the rule in D29 is only for our code).
  - **Dependency cost 2:** Because of instructor (`jiter<0.15`), which RAGAS uses, the `openai` package went down from 3.58 to 3.3. Since uv keeps a single lock file, this also affects the application. Tests, direct LLM calls and end-to-end questions work. If `langchain-openai` ever requires a newer `openai`, they may conflict.
  - **Maintenance:** 10 months between 0.4.3 and 0.4.4.
- **What RAGAS does inside** (`ragas/metrics/collections`, from the source code):
  - **Faithfulness:**
    1. The judge splits the answer into atomic claims.
    2. The judge decides for each claim whether it can be inferred from the context (NLI).
    3. Score = supported claims / all claims. With no claims (a refusal) it is `NaN`; so refusals are not scored and are measured with our own metric (8/8).
  - **Answer relevancy:**
    1. The judge looks at the answer, writes "which question was this answer given to?", and flags evasive (noncommittal) answers.
    2. Score = cosine similarity between the generated question and the real question (e5, with the `query:` prefix); 0 for an evasive answer.
    3. RAGAS asks this `strictness` times with the same prompt; at temperature 0 the questions come out the same, so `strictness=1`.
- **Bug found: the citation label penalty.**
  - In the first try, the judge was given the plain text of the chunks. The judge extracted the `[bge_m3, s.7, §4.2]` label in the answer as a separate claim and, not finding it in the context, said "not supported". A correct answer (q03) got 0.67.
  - Every answer that cites a source was penalized unfairly; the project's core feature was lowering the score.
  - **Fix:** The judge gets the context in the form the answering model saw it (`format_docs`: label + text). q02 and q03 rose to 1.0; answer relevancy did not change (it does not use the context). Pinned with a test.
- **Result** (depth-20 answers, D38; 30 answers; 0 not scored; 97–270 s per question, ~1.5 hours in total, MacBook Air M4):

| | Faithfulness | Answer relevancy |
|---|---|---|
| All (30) | **0.910** | **0.877** |
| "Correct" by hand (24) | 0.944 | 0.881 |
| "Wrong" by hand (6) | 0.770 | 0.860 |

- **RAGAS compared with correctness by hand:**
  - Of the 7 answers with faithfulness < 1, 3 are really wrong (q21, q39, q44); 4 are correct (q22, q24, q35, q43).
  - 3 of the wrong answers got faithfulness 1.0 (q14, q26, q33).
  - **An example the judge caught correctly (q44):** the claim "ReAct is better than CoT" was rejected with the right reason: "27.4 EM < 29.4 EM". The 4B answering model misread the table, the 12B judge read it correctly.
  - **An example where the judge was wrong (q22):** the claim "W = 4096 tokens" is written plainly in the context; the judge got stuck on the numbers 131K and 16K in the same paragraph and rejected it.
  - **What faithfulness misses by definition:**
    - q33: the model read the wrong row (SBERT instead of BM25), but the numbers it wrote are in the context: "faithful but wrong".
    - q14, q26: information that is correct in the context but does not answer the question.
  - **Answer relevancy does not discriminate on this set:** all answers are between 0.79 and 0.92; the wrong ones are also "relevant" to the question.
- **Conclusions:**
  1. **Faithfulness measures faithfulness, not correctness.** It answers "did it say something that is not in the context?"; it does not answer "did it answer the right question correctly?". Good for catching inventions, not for catching misreading or choosing the wrong row.
  2. **The judge makes mistakes too** (q22). Scores are a measuring tool, not the truth. The judge itself should also be checked by sampling.
  3. **Correctness needs a reference:** We have the expected answers. RAGAS's reference-based metrics (e.g. answer correctness / factual correctness) or a judge prompt that compares with the expected answer could be the next step; measured with the same judge.
- **Time:** 30 answers ~1.5 hours. That is why the full eval does not run in CI but locally before merging (the two-layer eval in CLAUDE.md).

### D40. Reference-based correctness: RAGAS AnswerAccuracy, 90% agreement with hand labels
- **Why:** Faithfulness does not measure correctness; it gives full marks to "faithful but wrong" answers (D39, q33). Since we have the expected answers, a measure comparing the answer directly with them was added.
- **RAGAS metrics considered** (from the source code):
  - **AnswerAccuracy** (NVIDIA's dual-judge approach): the judge compares the answer with the reference and says 0 (does not match), 2 (partly) or 4 (fully). A second prompt does the same job with the answer and the reference swapped. Score = average of the two / 4. 0.25 and 0.75 are cases where the two judges decided differently. 2 short calls per question. **Chosen.**
  - FactualCorrectness: the answer and the reference are split into claims and compared in both directions. Rejected: our expected answers are detailed, so short but correct answers would be penalized unfairly on the recall side.
  - AnswerCorrectness: claim-level F1 + embedding similarity. Rejected: similarity rewards "talking about the topic" and hides q33-type errors.
- **Design:**
  - All answerable questions (41) are scored. A refusal is a wrong answer; it gets 0 without asking the LLM.
  - "Not in the document" questions are not measured here but with the refusal rate.
  - On broken JSON, RAGAS retries and silently returns `NaN`; our code counts `NaN`s (0 in this run).
  - With `--metrics answer_accuracy` only this measure runs: 41 questions in 9 minutes (~1.5 hours together with faithfulness).
- **Result** (depth-20 answers, gemma3:12b, Apple M4):
  - Mean 0.433.
  - Score distribution: 0 → 11 questions, 0.25 → 4, 0.5 → 14, 0.75 → 9, 1.0 → 3.

| "Correct" threshold | Correct by the judge | Agreement with hand labels |
|---|---|---|
| **≥ 0.5** (partly or fully) | 26 (by hand: 24) | **37/41 (90%)** |
| = 1.0 (fully) | 3 | 20/41 |

- **It catches what faithfulness misses:** q33 (wrong table row) 0.25, q26 0.25, q21 0.25. Faithfulness had given q33 and q26 1.0.
- **Disagreements (at the ≥ 0.5 threshold, 4 questions):**
  - q44, q39, q14: the judge gave 0.5, I had counted them "wrong" by hand. All three are half right: in q44 the best method is right, "is ReAct better?" is wrong; in q39 the E5 part is right, the Contriever part is missing. In my hand evaluation I was stricter on comparison and yes/no questions.
  - q23: correct by hand, judge < 0.5. The answer reaches the right conclusion but skips the "~100B parameters" information in the expected answer.
- **Choice of threshold:** Chosen after looking at the results. But only the two natural options were compared ("partly or better" and "fully"); no intermediate values were tried to increase agreement.
  - "= 1.0" is not useful: the NVIDIA prompt says "all numbers and terms equivalent"; because of our detailed references, most correct answers get 0.5–0.75.
- **Mean by type:**

| Type | Mean |
|---|---|
| Single page | 0.600 |
| Comparison | 0.500 |
| Figure | 0.281 |
| Table | **0.250** |

  - The table weakness (D36, D38) also shows in the automatic measure.
- **Decision:** The main correctness measure of the full eval is "the share with answer accuracy ≥ 0.5" (26/41 in this run). It will be reported together with the mean. Counting by hand is now done only to check the judge by sampling.
- **Limits:**
  - Single run, single judge.
  - I (Claude) wrote the references from the same information as the answering model. 20 were verified by hand, 29 by evidence (D35).
  - The 90% agreement rests on 41 questions; all 4 disagreeing questions are of the "half right" kind.

### D41. Langfuse: locally with Docker (self-hosted v4), LangChain callback
- **Decision:** Langfuse locally, `infra/docker-compose.obs.yml` (profile `obs`).
  - Reasons: free; traces (questions, retrieved passages) do not leave the computer. Important if personal documents are used.
  - Alternative: Langfuse Cloud's free tier. No setup, but the data leaves.
- **Verified from the source** (not guessed):
  - The server is now **v4**. The official compose file (langfuse/langfuse `main`) was read; the images were pinned to the latest version, **4.88.0** (there is a release almost every day).
  - Python SDK **5.2.0**. It sends traces with OpenTelemetry; its dependencies are light (no `langchain-community`). Adding it did not downgrade any package.
- **Differences from the official file:**
  - No AI gateway. An optional proxy that routes LLM calls through Langfuse; no service depends on it.
  - `TELEMETRY_ENABLED=false`: no usage statistics go to Langfuse.
  - The only port opened to the computer is the web UI (3000), and only on `127.0.0.1`. In the official file, 3000 and MinIO's port were open on all network interfaces. The other services are only on Docker's internal network.
  - Of ~100 environment variables, only the needed ones were taken.
  - On first start, the organization, project, API keys and login user are created automatically with `LANGFUSE_INIT_*`; no sign-up in the UI is needed. The login email is a local name (`admin@example.com`); no real address was used.
- **Why a separate compose file:** Passwords are required with `${VAR:?...}`; if missing, a clear error is given. But compose performs this check on the whole file, including services whose profile is off. If it were in the main file, `docker compose up -d qdrant` would also fail on a machine without `infra/.env` (e.g. a fresh clone). This was seen by testing.
- **Passwords:** `infra/make_secrets.py` generates them with the `secrets` module (cryptographic randomness) and writes them to `infra/.env` (permissions 600, not in git).
  - It does not overwrite the file if it exists: the databases were set up with the first passwords, and new passwords would lock Langfuse out of its own data.
  - It adds the application's 3 settings (`LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_BASE_URL`) to the main `.env`.
  - It never prints a password to the screen.
- **Application side (`app/tracing.py`):**
  - LangChain calls the callbacks at the start and end of every step. Langfuse's `CallbackHandler` builds a nested trace tree per question from these events: inputs, outputs, durations, token counts.
  - **Trap:** `pydantic-settings` reads `.env` but does not write to environment variables; the SDK only looks at environment variables. So the client is built explicitly from the settings (`Langfuse(public_key=..., secret_key=..., base_url=...)`). The handler finds the client by its public key (a singleton, from the SDK source).
  - Without keys, nothing is imported or sent; pinned with a test.
  - Traces have tags (retriever, model). All questions of one answer eval run are collected in one session (`langfuse_session_id`).
  - The chain's steps got a `run_name`: `query`, `translate`, `retrieve`, `format_context`, `generate`. These show in the traces instead of generic names such as `RunnableSequence`.
- **Verified that the trace arrived (through the API, without looking at the UI):**
  - In v4 the old `GET /api/public/traces` was removed ("events_only mode"). Real-time reading is through `GET /api/public/v2/observations`; found in the server's OpenAPI file.
  - One question = 32 observations.
  - First run (cold): total 8.70 s = translation 3.68 + search 0.22 (dense 0.216, BM25 0.003) + answer 4.79.
  - The same question a second time: total 2.03 s = translation 0.54 + search 0.04 + answer 1.46.
  - In the first run Ollama was loading the model cold. Since it was the same question, Ollama's prompt cache may also have had an effect; the two effects were not separated.
- **Resource measurement** (`docker stats`, Apple M4, 8 GB assigned to Docker):
  - Langfuse ~3.1 GB of memory: web 1.2 GB, worker 0.9 GB, ClickHouse 0.9 GB, others < 0.1 GB.
  - Images ~4 GB of disk.
  - Running at the same time as the judge model (gemma3:12b, ~8 GB, Ollama outside Docker) can strain 16 GB: Langfuse should be stopped during the full eval.
- **Security note:** The login password and API keys are only in local `.env` files. The UI is reachable only from this computer.

### D42. Fast eval in CI: the chunk file in a GitHub Release, Qdrant in memory
- **Problem:** The fast eval needs the chunks (for BM25 and the vectors) and the index in Qdrant. PDFs, chunks and the index are not in git (CLAUDE.md); there is no Qdrant server in CI either.
- **Options considered:**
  - A) Putting the compressed chunk file (0.4 MB) into git.
  - **B) Publishing it as a GitHub Release asset. Chosen (user decision):** the derived data is not in the repo but in a release; the rule "index data does not go into git" does not change.
  - C) Having CI download the PDFs from arXiv and parse them with Docling. Rejected: slow (Docling takes 2.5 min even on an M4); it loads arXiv on every push; if arXiv is unreachable, CI breaks.
- **License (CC BY 4.0, the legal text was read):**
  - Section 2(a)(1): allows sharing the material in whole or in part, and sharing adapted material.
  - Section 3(a)(1): the person sharing must give the authors, the copyright notice (if any), a link to the license, a link to the material and **the changes made**.
  - Section 3(a)(2): this information can also be given by linking to a source that contains it.
  - Uploading to a release also counts as "sharing"; the conditions apply to B as well.
  - In `data/SOURCES.md` the authors, the license link and the list of changes were **missing**. The gap also existed for downloading the raw PDFs; it was noticed during this work and an "Attribution" section was added.
    - Authors were taken from the arXiv API.
    - Copyright notices were searched for in the parsed text. vLLM has "© 2023 Copyright held by the owner/author(s)" (ACM, SOSP '23). The ACM text in Docling belongs to the page of another paper (DocLayNet) shown as an example.
  - A `NOTICE.md` is added to the release: license link, authors, changes.
- **How it works (`eval/ci_data.py`):**
  - `build` (locally):
    - Compresses `data/chunks.jsonl` deterministically (`mtime=0`: same content, same `.gz`).
    - Derives the tag from the content's SHA-256 digest (`ci-data-93c3e5c62725`) and writes it to `eval/ci_data.json` (tag, digest, 1734 chunks, 18 papers).
    - Prints the `gh release create` command for the user to run.
    - Each chunk version has its own release; old ones are not deleted.
  - `verify` (CI): if the digest of the downloaded file does not match the record, CI stops.
  - **Staleness guard:** A test compares the local `data/chunks.jsonl` with the recorded digest. If chunking changes and no new release is published, it fails locally; CI does not measure with old chunks.
- **Qdrant in memory:** With `QDRANT_URL=:memory:`, `get_vectorstore` does not connect to a server but turns the chunks into vectors once per process and indexes them in memory.
  - The same setting also works for `app.ask`.
  - The results are exactly the same as with the server (R@5 0.768, MRR 0.509, evidence recall@5 0.587). On the M4, 1734 chunks are embedded in 25 s.
- **The CI job (`fast-eval`):**
  1. Download the chunk file and verify its digest.
  2. Take e5-small from the cache (`actions/cache`).
  3. Run the fast eval.
  4. Keep the result file and the log as artifacts.
  - A separate job from the unit tests: which one broke is visible separately.
  - Action versions were checked on GitHub: `checkout@v7`, `cache@v6`, `upload-artifact@v7`.
- **Quality gate:** the `--min-recall5` and `--min-evidence5` flags; below the threshold the eval exits with an error code. The thresholds were set after measuring in CI first.
- **First CI measurement** (GitHub Actions, Linux x86_64, CPU):
  - Recall@5 0.768, MRR 0.509, evidence recall@5 0.587; **in none of the 41 questions does the ranking differ from the Mac (M4, MPS).**
  - Embedding 217 s (25 s on the M4); the job ~4 min in total.
  - Thresholds: Recall@5 ≥ 0.74, evidence recall@5 ≥ 0.55 (about one question below). The exact current value was not chosen: a one-rank shift in one question would break CI and block deliberate changes that bring gains elsewhere. A threshold is only lowered deliberately, together with the change that needs it.
- **Improvement opportunity (not done):** If the vectors were cached by chunk digest + model name, 3.5 min would be saved per run (e.g. Qdrant's local on-disk mode + `actions/cache`). Premature optimization for now.

### D43. HTTP API: FastAPI, the chain is built once at startup
- **Why FastAPI:** Request and response schemas are defined with Pydantic; incoming JSON is validated automatically (empty question → 422). Interactive documentation is generated at `/docs`. A widely used Python API framework.
  - Alternatives: Flask (no schema validation and no automatic documentation, written by hand), Django (too heavy for an API).
- **Endpoints** (`app/api.py`):
  - `POST /ask`: the answer, its kind (answer/partial/refusal), the English query, the sources (label, paper, pages, section, chunk text), invented labels, time, models. Everything `app.ask` prints, as JSON.
  - `GET /health`: the number of points in the Qdrant index; 503 if unreachable.
- **The chain is built once:** with FastAPI's `lifespan` mechanism, when the application starts. Loading the embedding model takes ~11 s; it is not repeated for every request.
- **The endpoint is synchronous (`def`):** `chain.invoke` is synchronous. FastAPI runs synchronous endpoints in a separate thread pool; while one request waits for the LLM, others are not blocked. With `async def`, the synchronous call would block the event loop.
- **Error codes:** If the LLM server is unreachable (`openai.APIConnectionError`, `APITimeoutError`), **503** is returned instead of 500. It says "a dependent service is missing" instead of "server error".
- **Testability:** In tests, `create_app(engine_factory)` takes a fake engine (fake LLM and retriever). 8 tests run without Ollama, Qdrant and `.env`. For this, `flush()` is not called when tracing is off; `flush()` reads the settings and requires `.env`, so it would break in CI.
- **A real run** (Apple M4, qwen3:4b-instruct, `dense_tr_bm25_en`): startup ~11 s. `/health` showed 1734 chunks. The QLoRA question was answered correctly with sources in 10.1 s; no invented labels.

### D44. UI: Streamlit, a thin client of the API
- **Why Streamlit:** An interactive page with Python only, without writing HTML/JavaScript. Common for data and ML demos; the choice in CLAUDE.md.
  - Alternatives: Gradio (similar, more for model demos), React (a separate frontend project; too much for this phase).
- **Architecture: a thin client.** The page (`ui/app.py`) only calls the API over HTTP (`API_URL`); it loads no model.
  - Pros: the UI and the API can run in separate containers; the embedding model and the LLM client live in one place (the API); other clients (the MCP server in G3) could use the same API.
  - Cost: the API must also be running for the UI.
- **Streamlit's execution model:** On every interaction (button, text), the script reruns from top to bottom. The last answer is kept in `st.session_state`, otherwise it would disappear when clicking something else. The example question buttons fill the question box with an `on_click` callback.
- **Clickable sources:**
  - Each source is an expandable box: the title is the label and section, the content is the chunk text given to the LLM.
  - For each source the API returns a link that opens the PDF at exactly that page (`https://arxiv.org/pdf/<id>#page=N`; browsers' PDF viewers recognize the `#page=N` suffix). The arXiv id is read from `SOURCES.md`; for an unknown document the link is `None`.
- **Testability:**
  - The API call and error messages are in a module independent of Streamlit (`ui/client.py`). 8 tests with `httpx.MockTransport`, run in CI.
  - The page itself is tested without a browser using Streamlit's `AppTest` tool (2 tests; skipped in CI because they need the `ui` group).
  - Trap: `AppTest.from_file` resolves relative paths against the calling file's folder, not the working folder; an absolute path was given.
- **Privacy:** Streamlit sends usage statistics by default; turned off with `.streamlit/config.toml` (`gatherUsageStats = false`). The server listens only on `127.0.0.1`.
- **Dependency:** Streamlit (pandas, pyarrow, etc.) is in a separate `ui` group; it does not go into the API image.
- **End-to-end run** (the real API, with `AppTest`):
  - The question "By how many points does Mistral 7B beat Llama 2 13B on MMLU?" was answered correctly in 9.6 s as "60.1 − 55.6 = 4.5 points"; 5 sources were listed, and the first source's link opens page 5 of the PDF.
  - In D36 this question (q25) had been refused; with branch depth 20 both rows may have arrived together (single run).

### D45. Docker: one Dockerfile with two targets, the LLM on the host on a Mac, compose profiles
- **Images** (`infra/Dockerfile`, following uv's official Docker guide):
  - The uv binary is copied from the official image with a pinned version (0.13.9).
  - Dependencies are in a separate, cached layer (`--mount=type=cache`, `--no-install-project`): they are reinstalled only when `uv.lock` changes; a code change takes ~seconds.
  - The code is compiled to bytecode at build time with `UV_COMPILE_BYTECODE=1`. At runtime, the `app` user, not root.
  - `api` target: the main dependencies, PyTorch's CPU build on Linux (`2.15.0+cpu`, no CUDA; D23). **2.17 GB.**
  - `ui` target: only the `ui` group (`--only-group ui`: Streamlit, httpx, pydantic-settings), no PyTorch. **882 MB.**
  - `.dockerignore`: `.env`, `.git`, `data/`, `docs/`, `tests/` do not go into the image.
- **The data is not in the image:** `data/` is mounted read-only into the API container (chunks for BM25, `SOURCES.md`). The embedding model is downloaded once into a volume (`hf_cache`).
- **On a Mac the LLM is not in a container:** According to Docker's documentation, GPU passthrough to containers (`--gpus`) exists only on Windows, with WSL 2. On a Mac, Ollama in a container would run on the CPU only, very slowly.
  - So in the default setup the LLM is on the host (Metal); the API container reaches it through `host.docker.internal`.
  - Although Ollama listens only on `127.0.0.1`, Docker Desktop forwards this connection (tried: an answer in 8.9 s).
  - On Linux `host.docker.internal` does not exist by default; it was added with `extra_hosts: host-gateway`.
- **Profiles** (CLAUDE.md):
  - Default: Qdrant + API + UI.
  - `dev`: an Ollama container, `ollama/ollama:0.40.19` (Linux/Windows).
  - `gpu`: vLLM, `vllm/vllm-openai:v0.34.0`, NVIDIA GPU, ~11 GB image; **not tested** on a Mac.
  - `obs`: Langfuse (D41).
  - Which LLM to use is not in the code but in one variable: `DOCKER_LLM_BASE_URL`. The Docker equivalent of the model server rule.
  - Image tags and architectures were checked through the Docker Hub API (Ollama and vLLM: arm64 + amd64).
- **Network:** The main compose and the Langfuse compose have the same project name (`infra`), so they are on the same Docker network. The API container sends traces to `langfuse-web:3000` (tried: the traces arrived). All ports are only on `127.0.0.1`.
- **Bug found: with Langfuse off, every request waited ~7 s.**
  - Measurement: chain 1.96 s, request 10.06 s; chain 5.37 s, request 11.89 s.
  - Cause: the API called `flush()` after every request. `flush()` sends the pending traces and waits until it is done; without Langfuse, the request waited while the SDK retried.
  - The SDK already sends traces in the background on its own thread. `flush()` is only needed for CLI commands that exit right away.
  - Fix: no `flush()` in the API. Measurement: with Langfuse off, request 3.32 s / chain 3.25 s; with Langfuse on, the traces still arrive.
- **amd64:** Building with emulation (QEMU) on the Mac was slow and needed ~2 GB of extra disk (15 GB free). Instead, a `docker` job was added to CI: on GitHub's amd64 machines both images are built on every push and a short smoke test runs (CPU PyTorch, no PyTorch in the UI). The images are not uploaded anywhere.
- **Disk:** During the build, free space dropped to 8.9 GB. With `docker builder prune` and `docker image prune` it went back to 15 GB. The README recommends setting a disk limit in Docker Desktop.

### D46. Default retriever `hybrid_en`: D32's decision was reversed on the larger eval set
- **How it came up:** For the README's results table, four variants were measured again under the same conditions (49 questions, 18 papers, branch depth 20, e5-small, Apple M4). The decision in D32 had been made with 20 questions, 5 papers, depth 5 and only the page-level measure.
- **Fast eval** (41 answerable / 25 questions with evidence):

| Variant | Page R@5 | R@10 | MRR | Evidence recall@5 | `term` R@5 | `paraphrase` R@5 | `inference` R@5 |
|---|---|---|---|---|---|---|---|
| dense (TR) | 0.561 | 0.780 | 0.512 | 0.407 | 0.500 | 0.571 | 0.636 |
| bm25_en | 0.695 | 0.829 | 0.580 | 0.353 | 0.844 | 0.643 | 0.545 |
| **hybrid_en** | **0.780** | 0.866 | 0.539 | **0.707** | 0.719 | 0.893 | 0.727 |
| dense_tr_bm25_en (old default) | 0.768 | 0.866 | 0.509 | 0.587 | 0.719 | 0.893 | 0.682 |

- **Confirmed at the answer level** (rule: no search change is merged without measurement; in D33 search improved but answers did not):

| | dense_tr_bm25_en | hybrid_en |
|---|---|---|
| Answer accuracy ≥ 0.5 (judge gemma3:12b) | 26/41 | **29/41** |
| Answer accuracy mean | 0.433 | **0.470** |
| `paraphrase` questions correct | 11/14 | **13/14** |
| Correct refusal | 8/8 | 8/8 |
| Latency (median) | 10.1 s | 9.9 s |

- **The changed answers were read by hand; the judge's decisions correspond to real changes:**
  - **Gained:**
    - q05: refusal → the correct "query:/passage:". The sibling-paper problem of D34 was solved.
    - q21: "it can use all of the memory" → the correct "20.4–38.2%".
    - q23: now cites the right page (p.4).
    - q26: "Inner Monologue" → the correct Standard / CoT / Act-only.
  - **Lost:** q36 (correct answer → refusal).
- **Why it differs from D32:**
  - In D32 the two dense branches suppressed BM25's single branch in equal-weight RRF (q13). With deep lists (20) and questions asked by meaning, this seems to reverse: dense search with the English translation is strong exactly on such questions (`paraphrase` 13/14). This is an explanation; it was not measured separately.
  - **Lesson:** Decisions made with a small, term-heavy eval set must be measured again when the set grows. D32 had the note "to be measured again in Phase 7"; when it was measured, the decision changed.
- **Changes:**
  - `RETRIEVER=hybrid_en` (config, `.env.example`).
  - CI quality gate for `hybrid_en`: R@5 ≥ 0.75, evidence recall@5 ≥ 0.67 (about one question below).
  - **`eval.run --fast` now measures the retriever in `.env` by default.** Before, it measured the hard-coded `dense`; someone running it by hand could see the result of a retriever the system does not use. This was noticed while trying the gate.
- **Limits:** 41 questions, single run, single judge. +3 questions is meaningful but not conclusive. The extra dense branch adds ~9 ms to search; negligible next to the LLM's time.

### D47. Robustness to letter case: truecasing with names extracted from the corpus
- **User observation:** When the same question was asked with different capitalization, the answer could change.
- **Measurement** (the 41 answerable questions fully in lowercase, with Turkish rules: I → ı, İ → i; default `hybrid_en`):
  - Evidence recall@5 0.707 → **0.493**; Recall@5 0.780 → 0.695.
  - On average 3.9 of the 5 retrieved chunks stay the same; the set is exactly the same in only 12/41 questions.
- **Which component?** The effect was split into two sources (evidence recall@5):

| Condition | Evidence recall@5 |
|---|---|
| Original | 0.707 |
| Only the Turkish question in lowercase (dense e5) | 0.613 |
| Only the translation made from the lowercase question | **0.507** |
| Both together | 0.493 |

  - Most of the drop comes **from translation**: the model does not recognize names in lowercase. "ares" gets lost in translation ("what does it measure?"); "react" becomes "React" (the JavaScript library).
  - Check: translation is deterministic. Today's translation of the original questions equals the stored ones 41/41, and two translations of the same question are 10/10 the same. So the cause of the 31/41 changed translations really is the letter case.
- **Fix: truecasing** (`app/truecase.py`). As soon as the question enters the chain, known names written fully in lowercase are converted to their standard spelling.
  - The vocabulary was not written by hand but extracted from the corpus (791 names):
    - "Name-like" words: those with an uppercase letter after the first letter, or an uppercase letter together with a digit (QLoRA, vLLM, ARES, ReAct, ColBERTv2, GPT-4, MMLU).
    - Paper names from `SOURCES.md` (Ragas, Mistral, Contriever).
  - Two findings changed the rule:
    1. Names appeared in lowercase in URLs (`github.com/artidoro/qlora`). URL and path parts were removed from the count. The condition "never appears in lowercase" became "appears in lowercase at most 10% of the time" ("vllm" once, "vLLM" dozens of times).
    2. The most frequent capitalized spelling in the corpus came from headings ("3 QLORA Finetuning"). A spelling that is not all uppercase is preferred: QLoRA, Ragas, Self-RAG.
  - **Safeguards:**
    - Only words written **fully in lowercase** change; a name the user wrote with capitals stays as it is.
    - Words with only an initial capital (author names) do not enter the automatic list; if "Kim" had entered, the Turkish question word "kim" (who) would break.
    - Turkish ı/i are folded ("ıssup" → ISSUP).
    - In the lowercase questions of the eval set, all 39 changed words are names; no Turkish word.
- **Result** (`uv run python -m eval.robustness`, Apple M4, translation with qwen3:4b-instruct):

| | Recall@5 | Evidence recall@5 |
|---|---|---|
| Original | 0.780 | 0.707 |
| Original + truecasing | 0.780 | 0.707 |
| Lowercase | 0.695 | 0.493 |
| **Lowercase + truecasing** | **0.805** | **0.707** |

  - The lowercase loss closed completely; the original questions were not affected (truecasing changes nothing in them).
  - Per question, only q23 (slightly worse) and q31 (better) differ; the translation differs by a few words.
- **In the real system:** "ares, bir rag sistemini..." and "ARES, bir RAG sistemini..." now give the same translation, sources and answer.
- **Implementation:** The first step of the chain (`truecase`, visible in traces); the API, CLI, answer eval and fast eval use the same step. The vocabulary is built once at startup. 5 tests.
- **Limits:**
  - It cannot fix a name that does not appear as a name in the corpus (a new model).
  - "llama" is not on the list because it also appears as the animal; "llama 2" written in lowercase is not fixed.
  - The robustness test needs the LLM, so it runs locally, not in CI.

### D48. Model comparison: Qwen3 4B vs Qwen2.5 14B, with the same context
- **Question:** "Is a small model + good search enough?"
- **Choices** (user decisions):
  - **The larger model is qwen2.5:14b** (Ollama, 4-bit, 9 GB).
    - The larger instruct version of Qwen3 (30B-A3B, 19 GB at 4-bit) fits neither the 16 GB Mac nor Colab's T4 (16 GB).
    - gemma3:12b could not be the answering model because it is the judge (self-preference, D39).
    - phi4 is mostly English.
  - **A commercial API was not measured:** the project stays free (CLAUDE.md, cost rule).
  - **The vLLM benchmark (Colab) was postponed:** no connection to Colab's free T4 could be made, and the notebook was removed.
    - The root cause of the error in earlier attempts was found: vLLM 0.31–0.34 imports the `cutlass` module when starting on a GPU.
    - The module is installed but can only be found through a `.pth` file when Python starts. A notebook session opened before the installation does not see it.
    - The T4 has no FlashAttention 2; Triton attention must be selected.
- **Experiment design: the answering model as the single variable.**
  - The translation model was separated with `TRANSLATE_MODEL` and is always qwen3:4b in the comparison. So search and context are the same for both models.
  - Verified: in 49 of 49 questions the 5 chunks in the context are exactly the same.
- **Correctness** (hybrid_en, 18 papers, judge gemma3:12b, answer accuracy ≥ 0.5):

| | qwen3:4b-instruct | qwen2.5:14b |
|---|---|---|
| Correct answers (judge) | 29/41 | 34/41 |
| Correct answers (judge + hand correction) | 29/41 | **33/41** |
| Mean answer accuracy | 0.470 | 0.561 |
| Table | 3/10 | **8/10** |
| Inference (`inference`) | 6/11 | **11/11** |
| Comparison | 7/8 | 8/8 |
| Figure | 4/8 | 5/8 |
| Single page | **15/15** | 13/15 |
| `paraphrase` / `term` | 13/14 · 10/16 | 13/14 · 10/16 |
| Correct refusal | 8/8 | 8/8 |

- **Hand check (the changed answers were read):**
  - q31 correct. q45 and q25 partly correct.
  - **The judge was wrong on q33:** the 14B said "a 7.3-point gain in BM25", the correct value is 4.4. The judge gave 0.5; it is generous about the correctness of numbers (similar to the partly correct answers in D40).
  - **The 14B collapsed on q02:** in the middle of the answer it switches to Chinese and makes up unrelated text (about copyright). The 4B had answered correctly. A single Chinese word had been seen in the 4B too (D38); in the 14B the whole answer breaks. For a user this is far more harmful than "Dokümanda bulamadım". A concrete example for G2 (output validation).
- **Interpretation:**
  - **With good search, the small model is enough for single-page questions and questions asked by meaning** (15/15, 13/14; the 14B is not better).
  - **It is not enough for table reading and inference:** with the same table rows in front of them, the 14B gets 8/10, the 4B 3/10. The diagnosis "the bottleneck is the LLM's table reading" from D36 and D38 was confirmed.
- **Speed** (`eval.llm_speed`: 49 real prompts, answer generation only, one at a time; Apple M4, 16 GB):

| | qwen3:4b | qwen2.5:14b |
|---|---|---|
| Latency p50 / p95 | 7.1 / 17.5 s | 32.8 / 49.4 s (**invalid:** heavy swapping) |
| Swap during the measurement (pages read from disk) | 51k (~0.8 GB) | 477k (~7.5 GB) |
| Answer decoding speed (Ollama API, single prompt) | 22.8 tokens/s | 7.1 tokens/s |
| In memory (Ollama) | 3.2 GB | 9 GB |
| Price | none (local) | none (local) |

- **Lessons about the measurement environment:**
  1. **Docker Desktop keeps its assigned memory (8 GB) reserved even when the containers are stopped** ("wired"; not visible in the process list). With it open, even the 4B fell into swap. The speed measurements were made with Docker closed. Recommendation: Docker Desktop's memory limit from 8 to 6 GB.
  2. **Latency measured with swapping is invalid.** `eval.llm_speed` now writes the swap pages during the measurement together with the result; two dirty measurements were removed from the results.
  3. **Live translation + the 14B answering model forced Ollama to swap two models on every question:** they do not fit in memory together; the 9 GB model was reloaded from disk on every question. So the answer eval took ~1 hour (correctness was not affected). `eval.run --answers --stored-translations` was added: stored translations, only the answering model in memory.
  4. For the 4B, most of the latency is probably prompt processing (~1100 tokens; writing an answer of 53 tokens ~2.3 s). But a prefill measurement that does not hit the cache has not been made yet.
- **Decision:**
  - On this computer the default **stays qwen3:4b-instruct:** the 14B is impractical because of memory (does not fit together with Docker, ~3× slower decoding, collapses as in q02).
  - On stronger hardware (a GPU server, the `gpu` profile) the larger model can be used without code changes, only with `LLM_MODEL`.
  - Ways to improve table and inference questions with the small model: a table reading tool (G1, LangGraph), turning tables into text row by row (D36).
- **Limits:** 41 questions, single run, single judge (the judge is generous with numbers, q33). Speed measurements on one computer; vLLM and GPU not measured.

### D49. OCR removed from the scope
- **Situation:** The first version of CLAUDE.md asked for OCR for scanned pages. All 18 papers in the corpus are digital PDFs (arXiv): they have a text layer, no OCR is needed.
- **Decision (user):** OCR was removed from the core version.
- **Why:**
  - It is hard to find an openly licensed (CC BY / CC0), scanned paper on the topic. Even if found, OCR quality measured on a single document would not give a meaningful result.
  - Adding a feature that cannot be measured goes against the project's rule "every number comes from a measurement".
- **What is in the code:** `ingest/parse.py` runs Docling with the default settings. In those settings OCR is on (`PdfPipelineOptions().do_ocr` → `True`, checked in the installed version). So text areas embedded as images may go through OCR. But its quality was neither tested nor measured; we do not say "it supports scanned documents".
- **If needed:** An eval question with an openly licensed document with scanned pages is added, and OCR quality is measured. Chunking and search do not change.

### D50. Exposing search as an MCP server (G3)
- **Context:** For the extended version, larger "research agent" plans were considered: downloading external papers, human approval, a checkpointer, a multi-tool agent. They were found too complex for the project. The simpler plan: first an MCP server (this note), then a small LangGraph flow (G1).
- **What MCP is:** The Model Context Protocol lets an LLM application use external tools through a common protocol (JSON-RPC). There are two sides:
  - **Client (host):** the application with the LLM: an agent, an IDE, a desktop chat app or the MCP Inspector.
  - **Server:** the program with the tools; it has no LLM. It lists its tools (name, description, the JSON Schema of the arguments) and runs them when called.
  - Flow: the client gives the tool list to the model → the model says "call this tool with this argument" → the client forwards it to the server → the result goes back to the model → the model writes the answer.
  - A server can offer three kinds of things: **tools** (the model calls them), **resources** (readable data), **prompts** (ready templates).
- **What was exposed:**
  - `search(question, k)`: the whole pipeline of `app.ask` except the answer step (truecase → TR→EN translation → hybrid search). Returns chunks with citation labels.
  - `papers://list`: the papers in the corpus.
- **Why the server has no answering LLM:** The client's model already writes the answer. If the server ran a second model, it would be slower, and our prompt would decide the client's citation style. The only LLM call is the query translation BM25 needs.
- **Why stdio:** The simplest transport for a local tool. The client starts the server as a subprocess; no port, authentication or network setup is needed. For remote use, the same code can be served over HTTP with `mcp.run(transport="streamable-http")` (not tried).
- **Code duplication removed:** The retriever and translator setup was written separately in the CLI (`app.ask`) and the API (`app.api`). So that MCP would not be a third copy:
  - `build_components(settings)` builds (retriever, translator) from the settings.
  - `build_search_chain` is the search half of the chain; `build_chain` adds the answer step to it.
  - Behavior did not change; the existing tests passed.
- **SDK version (verified, `mcp` 2.3.0):** The `FastMCP` class of older tutorials has been replaced by `from mcp.server import MCPServer`; the decorators are the same (`@mcp.tool()`, `@mcp.resource()`). The tool schema is generated from type hints and `pydantic.Field` limits: `k` between 1 and 10, the question cannot be empty. A call outside the limits returns an error; there is a test for it.
- **Behaviors checked in the source code:**
  - In stdio mode the SDK reserves stdout for the protocol and redirects other output (our `print`s) to stderr. The protocol does not break.
  - Synchronous tool functions run in a separate thread (`anyio.to_thread`); a long search does not block the server.
  - The SDK sets the root logger to INFO by default. Every HTTP request to Qdrant, Ollama and Hugging Face went to the log; set to `log_level="WARNING"`.
  - `mcp dev app/mcp_server.py` loads the file by its path and the `app` package cannot be found (tried: `ModuleNotFoundError`). The Inspector is opened directly with `npx @modelcontextprotocol/inspector uv run python -m app.mcp_server`.
- **Heavy loading deferred:** The embedding model loads at the first search, not when the server starts. A client that connects and lists the tools is not kept waiting.
- **Measurement (Apple M4, multilingual-e5-small, translation with qwen3:4b-instruct):**
  - stdio connection 0.5 s.
  - First search ~12–13 s (including model loading), later searches 0.7–0.8 s.
  - A single measurement, indicative.
- **Tests:**
  - `tests/test_mcp_server.py`: a real MCP `Client` connects to the server in the same process; the retriever and translator are fakes (no Qdrant and no LLM, runs in CI).
  - By hand: `search` calls through a real stdio subprocess and the Inspector CLI returned chunks with citations.
- **A translation problem seen (not changed):** The question "QLoRA ve vLLM ... benzer bir fikri kullanıyor" was translated as "What is the idea they are using ..."; the paper names dropped out of the English query. Since the Turkish dense branch carries the names, chunks came from both papers. A similar example to the translation errors in D32/D35; also a note for per-paper search in G1.
- **End to end with Claude Desktop (user decision, verified by hand):**
  - Setup: `mcpServers` in `claude_desktop_config.json`. The full path of `uv` as `command`, the project folder with `--directory`.
  - In the first try the server did not appear. Cause: the app reads the config file only at startup, and the config was written 13 s after the app was opened (log: "no stdio servers connected"). After quitting with ⌘Q and reopening, it connected ("Connected to paper-assistant (1 tools)").
  - Question: "QLoRA belleği nasıl azaltıyor?" (How does QLoRA reduce memory?) Claude first read `papers://list`, then called `search` on its own decision (the embedding model loaded at that moment; the app's log does not show a `tools/call` line, but the "paper-assistant: Search" tool call is visible on screen: `docs/images/claude_desktop_mcp.png`).
  - All 10 numerical/technical claims in the answer were found in the chunk of the labeled page (checked against `data/chunks.jsonl`; e.g. 780 GB → 48 GB p.2, block size 64/256 p.5, limitation p.15).
  - Flaws: (1) Claude added the section name to the label (`[qlora, s.2, §1 Introduction]`); our `check_citations` looks for an exact match and would count this as "invented". (2) It said "no other paper was found in the database"; wrong (there are 18 papers; only this question's results were from QLoRA).
  - Privacy: the question and the returned chunks go to the client's model provider. The chunks come from CC BY papers.
- **Honest summary:** "I exposed the retrieval layer as an MCP server; Claude Desktop uses this tool to give answers with sources (verified by hand); tested with the MCP Inspector and automated tests." The answer quality here is Claude's. It is not mixed with the measured results in the README (qwen3:4b); no measurement was made with Claude Desktop.

### D51. Evidence for the first 20 questions; the oracle context experiment: do the errors come from search or from the model?
- **Question (user):** Does qwen3:4b's 29/41 result come from the model or from search?
- **Prerequisite: evidence was added to the first 20 questions.**
  - The hand-verified q01–q20 had no quotes (the `evidence` field did not exist yet then, D35). So evidence recall was measured on only 25 questions.
  - q01–q16: verbatim quotes from the parsed text of the source page. In table questions the quote is the table's Markdown row (e.g. `| Ragas | 0.95 | 0.78 | 0.70 |`).
  - q17–q20: `absent_terms`. Weak point: in q17 (QLoRA's training cost) "dollar" and "$" could not be used; they appear in a chat example in the paper ("Lee ... charges $33"). Instead "usd", "price", "cost of training". In q20 "1024" could not be used (it appears as the input length).
  - **A gap in the check script was closed:** `eval.check_evidence` only checked `verified: false` questions; quotes added to hand-verified questions would have stayed unchecked. Now every question with quotes is checked. Result: 49/49 passed, 0 quotes split across two chunks.
- **The base of evidence recall changed (25 → 41 questions):**

| Retriever | 25 questions (2026-11-28) | 41 questions (2026-12-02) |
|---|---|---|
| Dense TR | 0.407 | 0.362 |
| BM25 EN | 0.353 | 0.370 |
| Dense TR + BM25 EN | 0.587 | 0.496 |
| **hybrid_en (default)** | 0.707 | **0.593** |

  - The page-level numbers came out exactly the same for all four retrievers (reproducibility).
  - The new 16 questions average ~0.41 on their own: the first, hand-written questions are harder at chunk level (q08, q09: right page, wrong chunk; D28).
  - The ranking did not change; the default retriever is still the best.
  - **CI gate** `--min-evidence5` 0.67 → 0.57. Same rule ("about one question below the measured value", 1/41 ≈ 0.024). The measure was not loosened; its base was widened. Without the change CI would have been red.
- **The oracle context experiment (`eval.run --answers --oracle`):**
  - The chunks containing each question's evidence quotes are put **at the start** of the context; the remaining places are filled up to 5 with the normal search results.
  - Why fill: if only the oracle chunks were given, the context would get both shorter and cleaner; two variables would change at once. This way the only difference is "the evidence is certainly in the context".
  - Same model (qwen3:4b-instruct, temperature 0), same prompt, live translation, same judge (gemma3:12b, answer accuracy). "Not in the document" questions ran with normal search: 8/8 correct refusals.
  - Reproducibility check: in the 5 questions whose context stayed exactly the same as the baseline, the answers were also exactly the same.
- **Result** (41 answerable questions; answer accuracy ≥ 0.5):

| | Baseline (real search) | Oracle (evidence in context) |
|---|---|---|
| **Correct** | 29/41 | **35/41** |
| Mean answer accuracy | 0.470 | 0.610 |
| Single page | 15/15 | 14/15 |
| Table | 3/10 | **7/10** |
| Figure | 4/8 | **7/8** |
| Comparison | 7/8 | 7/8 |

- **Breakdown of the baseline's 12 wrong answers:**

| Cause | Questions | Count |
|---|---|---|
| **Search only:** the evidence was not in the context; correct once given | q08, q09, q12, q13, q25, q31, q36 | 7 |
| **Model only:** the evidence was in the context, still wrong | q32, q33, q45 | 3 |
| **Both:** no evidence, and still wrong once given | q11, q15 | 2 |

  - The 7 answers that turned correct with the oracle were read by hand; all are really correct (in q31 the difference is not written, the numbers are correct).
  - q23 moved the other way (0.5 → 0.25): both answers are essentially the same ("No", but the ~100B scale finding is missing). Not a model error but the judge's borderline noise. A ±1-question swing is expected in a single run.
- **Interpretation:**
  - **Most errors come from search.** With perfect search, the 4B model would go from 29 to 35/41. For comparison: with the same (real) search, the 14B model gets 33/41 (D48). So on this corpus **improving search can pay more than making the model 3.5× larger**. This supports the project's "the hard part is search" principle with numbers. (Note: 35/41 is a judge count, 33/41 a judge count + one hand correction; both single runs.)
  - **4/6 of the remaining model errors are needless refusals:** in q11, q15, q32, q45 the model says "Dokümanda bulamadım." with the evidence in the context. The 4B applies the prompt's "refuse if it is not in the context" rule too strictly. The other two (q23, q33) are misreading/miscalculation.
  - **The table bottleneck splits in two:** the 3/10 → 7/10 part is search (the needed row did not arrive: q08, q09, q25, q31); the remaining 3 table errors (q32, q33, q45) are the model. The diagnosis "the bottleneck is the LLM's table reading" from D36 was only partly right.
- **The resulting priorities:**
  1. Search: table and figure chunks should reach the right row/caption (table caption repetition, D36; R@1 = 0 on figure questions).
  2. A small measurable step on the model side: a prompt change that reduces needless refusals. The correct refusal rate (8/8) must not get worse.
  3. G1 (LangGraph) is shaped by this finding: a re-search loop on refusal cannot fix a needless refusal with the evidence in the context (a model problem, not a query problem). Per-paper search does not promise a gain on comparison questions (7/8 → 7/8, unchanged); q15's problem is on both sides.
- **Limits:** Single run, single judge (gemma3:12b, possibly generous with numbers). The oracle puts the evidence at the start of the context; "the right chunk at rank 1" may also help (the order effect was not measured separately). Claude chose the evidence quotes for the first 20 questions; they are consistent with the hand-verified answers and a script checked that they are on the page.

### D52. The search side: reranker re-measured, context 5 → 8 tried; the defaults did not change
- **Context:** According to D51, 7 of the 12 wrong answers come from search. First a diagnosis, then the cheapest levers.
- **Diagnosis** (rank of the missed evidence chunk; the fused list and each branch separately, with stored translations):
  - q36, q25, q31, q12: at ranks **6–10** in the fused list. They do not reach the model because the context is cut at 5.
  - q13 and q11: **rank 1 in BM25**, but they fall to 14 and 28 in RRF because the two dense branches do not find them. In `hybrid_en` dense has 2 of 3 votes (D32). q11 also has a translation error ("deneme" → "trial").
  - q09: the pieces of Table 13 (Recall@20) get ahead of the sought Table 2 (Recall@100). q08: the near-identical pieces of Self-RAG's Table 2 (D36). q15: Ragas's definition of faithfulness is not near the top in any branch (rank 49).
- **1. The reranker, again with 41 questions (fast eval, D33):**

| hybrid_en | ev_recall@1 | ev_recall@3 | ev_recall@5 | ev_recall@10 | Latency (median) |
|---|---|---|---|---|---|
| No reranker | 0.159 | 0.337 | **0.593** | 0.715 | 48 ms |
| + ms-marco-MiniLM (EN) | 0.191 | 0.451 | 0.589 | 0.760 | 150 ms |
| + bge-reranker-v2-m3 | 0.297 | 0.541 | 0.598 | 0.756 | 2.7 s |

  - The reranker moves evidence up **within** the top 5 (@1, @3), but brings no new evidence into the top 5 (@5 the same). The decision did not change: off by default.
- **2. Context 5 → 8 (`CONTEXT_K`, now a setting):** Evidence recall is 0.593 at @5 and 0.715 at @10; part of the evidence waits at ranks 6–10. Answer eval and judge (gemma3:12b, answer accuracy):

| qwen3:4b-instruct, hybrid_en | 5 chunks | 8 chunks |
|---|---|---|
| Correct (≥ 0.5) | 29/41 | 30/41 |
| Mean answer accuracy | 0.470 | 0.506 |
| Table / figure / comparison / single page | 3/10 · 4/8 · 7/8 · 15/15 | 4/10 · 6/8 · 6/8 · 14/15 |
| Correct refusal | 8/8 | 8/8 |
| Invented citation label | 0 | 2 (q28, q42) |
| Latency median | 9.9 s | 11.4 s |

  - Gained: q12, q31, q36 (the evidence is now in the context). Lost: q39 (refused with the longer context), q23 (judge borderline noise; the same question also flipped in D51).
  - **Net +1, within a single run's noise (±1).** Cost: ~15% latency, 2 broken citation labels (q28 `[ares, s.1]` without a section; more labels, more confusion).
  - **The main finding:** with 8 chunks, more questions were refused although their evidence was fully in the context: q25 (2/2), q45 (2/2), q32 (1/1), q39 (2/3). Even when search brings the evidence, the 4B's needless refusal (D51) eats the gain.
- **Decision:** `CONTEXT_K` stays at 5. 8 did not show a measurable gain.
- **Next step:** The bottleneck is now clearly the model's needless refusal. Growing or reordering the context brings no gain until this is fixed. First a measured prompt change for the refusal behavior; then (if needed) BM25's weight in RRF (q13, q11) and the table chunk structure (q08, q09).
- **Limits:** Single run, single judge; no value other than 8 (6, 7) was tried.

### D53. Prompt v2 against needless refusals: no gain, v1 stays
- **Context:** According to D51 and D52, most remaining model errors are needless refusals: the 4B says "Dokümanda bulamadım." with the evidence in the context. Hypothesis: the prompt's "use only facts **stated** in the context" (rule 1) and "if the context does not contain the answer, refuse" (rule 3) are read together as "refuse unless the answer is written out". Most refused questions needed the answer to be derived: a difference (q25, q45), a ratio (q32), combining two passages (q15, q39).
- **Change (v2, `app/ask.py` `SYSTEM_PROMPT_V2`):**
  - Explicit permission to combine passages and to compute simple results (differences, ratios) from numbers in the context; the numbers used are shown.
  - In Markdown tables, a value is read by its row and column header.
  - Refuse only if "the facts needed for the answer" are not in the context; facts that can be derived count as being in the context.
  - A partial-answer rule was left out on purpose: if two changes are measured at once, which one had the effect cannot be separated.
  - `PROMPT_VERSION` setting (`v1` | `v2`, default `v1`); `_promptv2` is added to the result file name.
- **Measurement** (qwen3:4b-instruct, hybrid_en, 5 chunks; judge gemma3:12b, answer accuracy ≥ 0.5; M4 MacBook Air, Ollama):

| | v1 | v2 |
|---|---|---|
| Correct | 29/41 | 29/41 |
| Mean answer accuracy | 0.470 | 0.494 |
| Table / figure / comparison / single page | 3/10 · 4/8 · 7/8 · 15/15 | 4/10 · 4/8 · 6/8 · 15/15 |
| Correct refusal ("not in the document") | 8/8 | 8/8 |
| Refusals on answerable questions | 11 | 10 (+2 partial) |
| Invented citation label | 0 | 1 (q33) |
| Latency median | 9.9 s | 9.8 s |

  - Swapped: q32 fixed (0 → 0.75), q39 broke (0.5 → 0, now a refusal).
  - q32's "fix" is weak: the answer starts with a wrong calculation ("0.61 times"), then turns to the right result (1.83 times). The judge rewarded the final answer; a user reading the first line gets the wrong number.
  - **The targeted q25 and q45 are still refused.** In q45 the evidence table is the first piece of the context and clean, yet refused.
- **Diagnosis (the main finding):**
  - The refusals depend on **wording**. 5 of the 11 `inference` questions (q15, q25, q32, q39, q45) are refused. These questions do not use the names in the table: "the smallest model" = `mE5small`, "the classic method based on word matching" = `BM25`. The model cannot link the question's wording to the name in the context.
  - **With the same v1 prompt, the 14B (qwen2.5:14b, D48) answers all five of them** (judge 0.5–0.75; e.g. q45: "mE5small beats BM25 by 21.5 nDCG@10 points"). So the problem is not how the prompt is written but the 4B's capacity.
- **Decision:** The default stays v1. v2 showed no measurable gain (29 = 29, ±1 noise) and brought one invented label and a self-contradicting answer. v2 stays in the code for comparison.
- **Result and options:** With the 4B, the remaining errors now fall into two groups: search (q08, q09, q13, q11: the evidence does not enter the context) and the small model's limit in matching wording (inference questions). The second is solved not with the prompt but with the choice of model (14B: more accurate, slower, D48) or with training (LoRA, extended scope).
- **Limits:** Single run, single judge; only one prompt variant was tried. The judge may be generous with numbers (q32).

### D54. BM25's weight in RRF: raising it makes things worse, it stays 1
- **Context:** The D52 diagnosis: the evidence of q13 and q11 is at rank 1 in BM25, but because dense has 2 of 3 votes in `hybrid_en`, it falls to 14 and 28 in the fused list. Hypothesis: giving the BM25 branch more weight brings these evidence chunks into the top 5.
- **Change:** `BM25_WEIGHT` setting (default 1); dense branches weigh 1, the BM25 branch `bm25_weight`. RRF score: `Σ weight / (60 + rank)`. `EnsembleRetriever` uses the weights in this formula without normalizing them (verified in the langchain-classic source code). Fast eval: `--bm25-weight`; added to the result file name as e.g. `_bm25w2`.
  - The old equal weights (1/3) and the new 1s give the same ranking (only the ratio matters). Verified: the w=1 run gave the same numbers as the 12-02 baseline.
- **Measurement** (fast eval, 41 questions, stored translations, depth 20, multilingual-e5-small; M4 MacBook Air):

| BM25 weight | ev_recall@1 | ev_recall@3 | ev_recall@5 | ev_recall@10 | Page R@5 | MRR |
|---|---|---|---|---|---|---|
| **1 (current)** | 0.159 | 0.337 | **0.593** | 0.715 | 0.780 | 0.539 |
| 1.5 | 0.159 | 0.329 | 0.520 | 0.724 | 0.768 | 0.534 |
| 2 | 0.175 | 0.329 | 0.520 | 0.699 | 0.793 | 0.547 |
| 3 | 0.199 | 0.289 | 0.480 | 0.646 | 0.793 | 0.575 |

  - Gained at w=2: q11. Lost: q05, q26, q37, q44. At w=3, q03 and q28 are lost as well.
  - Page-level R@5 and MRR rise slightly, but what reaches the model is the chunk; chunk-level evidence recall@5 drops.
- **Why q13 does not come even at w=3:** The weight raises not only the evidence but every chunk in the BM25 list. At w=3, rank 1 goes to `qlora-0034`: 2nd in BM25 and also in both dense lists (3/62 + dense scores > 3/61). RRF rewards a chunk found by several branches; whatever the weight, a chunk found only by BM25 usually cannot beat a candidate common to all three branches. q13's real problem: dense does not find the figure chunk (`qlora-0010`).
- **Decision:** `BM25_WEIGHT` stays at 1. The answer eval was not run: search got worse, so there is no need.
- **Lesson:** A hypothesis built by looking at individual questions (q13, q11) worked the other way in total. Dense's 2 votes rescue paraphrases that BM25 misses; we lost those questions.
- **Limits:** Only 4 values between 1 and 3; values below 1 were not tried (dense's weight would grow: `dense_tr_en` was already measured, D46).

### D55. G1 pre-measurement: per-paper search does not improve comparison questions
- **Context:** The G1 graph in the simple plan was going to split comparison questions into papers with an LLM router and search each paper separately. Rationale: comparison is the weakest type (evidence recall@5 0.417, 8 questions) and in some questions the top 5 are filled by one paper (q28: 5/5 ares, q29: 5/5 self_consistency, q46: 5/5 reflexion). Before building the graph, the **upper bound** was measured: instead of the router, the right papers from the eval set were given (an oracle router). If there is no gain even with a perfect router, the graph is unnecessary.
- **Measurement** (8 comparison questions, stored translations, hybrid_en; a one-off script, LLM: qwen3:4b-instruct, M4 MacBook Air):

| Method | evidence recall@5 |
|---|---|
| Baseline (hybrid_en, top 5) | **0.417** |
| Per-paper filtering: each paper's chunks from the fused ranking, in turn (A1, B1, A2, …) | 0.375 |
| Sub-queries: the LLM writes a separate English query per paper, separate search in each paper | 0.292 |

- **Why it does not work:**
  - The evidence is not near the top even within its own paper: q14 `e5` rank 18, q15 `ragas` 14, q39 `contriever` 33, q47 `vllm` 37. The paper filter picks the right paper, but searches inside it with the wrong query.
  - The whole question as one query carries the terms of both sides together; the evidence sentences are written with other words (Contriever: "samples independently two spans from a document").
  - The 4B's sub-queries stay generic and often copy the paper title into the query (q16, q46, q47); title words match every chunk and disturb the ranking.
- **Decision:** G1's `route` + per-paper search is not built. It was eliminated without measuring the router itself, because its upper bound stayed below the baseline.
- **Lesson:** Before building an expensive component (an LLM router, a graph), measuring the case where it works perfectly (oracle) cheaply shows whether there is any gain. The same method as the oracle context experiment in D51.
- **Limits:** 8 questions, single run, a single sub-query prompt. Sub-queries written by a stronger model were not tried.

### D56. LangGraph: one more try with extra context on refusal (G1)
- **Context:** D55 eliminated per-paper search. The remaining weakness that can be targeted from the measurements: the evidence of q12, q31, q36 is at ranks 6–10 in the fused list (D52). Giving everyone 8 chunks won these, but brought latency and 2 invented labels on all questions. The idea: give extra context only when the model refuses.
- **What LangGraph is:** It defines the flow as a graph.
  - **State:** the shared dictionary the nodes read (`TypedDict`). Each node returns only the keys it changes, and LangGraph merges them into the state.
  - **Node:** an ordinary function.
  - **Edge:** fixes the order. **Conditional edge:** a function that looks at the state picks the next node; loops are built with it.
  - `compile()` turns the graph into a LangChain Runnable (`invoke`, Langfuse callbacks work as before).
- **The graph (`app/graph.py`):**

```
START → retrieve (top 10 chunks) → answer (with the top 5) → full refusal on the 1st try? ─ no → END
                                      ▲                                     │ yes
                                      └──────── expand (10 chunks) ◄────────┘
```

  - Search and answer generation are the same code as in `app/ask.py` (`build_search_chain`, `build_generate`); the only difference from the baseline is the flow.
  - The first try's context is exactly the same as the baseline's: the top 5 of the k=10 list equal the k=5 list (the same fused ranking at the same depth).
  - **The decision is deterministic** (`answer_kind`), not left to the LLM. No new query is written: queries written by the 4B made search worse (D55).
  - At most one extra try (the `attempts == 1` condition, tested). Partial answers are not retried.
- **Why not a free agent:** The 4B's tool-calling reliability was not measured; deterministic branching is testable and repeatable in the eval. The graph makes the "when to give more context" decision with a cheap rule.
- **Measurement** (49 questions; qwen3:4b-instruct, hybrid_en, 5 → 10 chunks, prompt v1; judge gemma3:12b, answer accuracy ≥ 0.5; M4 MacBook Air, Ollama):

| | Baseline (chain) | Graph |
|---|---|---|
| **Correct** | 29/41 | **32/41** |
| Mean answer accuracy | 0.470 | 0.518 |
| Table / figure / comparison / single page | 3/10 · 4/8 · 7/8 · 15/15 | 4/10 · 6/8 · 7/8 · 15/15 |
| Correct refusal ("not in the document") | 8/8 | 8/8 |
| Invented citation label | 0 | 0 |
| Got a second try | – | 19/49 (11 answerable + 8 "not in the document") |
| Latency median / p95 | 9.9 / 22.4 s | 12.0 / 29.8 s |

  - **Gained:** q12 (0 → 0.75), q36 (0 → 0.5), q31 (0 → 0.5). **Lost: none.** The kind of answer for the 30 questions answered on the first try is 30/30 the same as the baseline.
  - The difference from the 8-chunk try in D52: there it was +3 / −2 with 2 invented labels; here extra context goes only to questions that got a refusal, and the other questions do not change at all.
  - **Read by hand:** q12 and q36 are really correct. In q31 a number is garbled ("55g", should be 56.5%); the judge counted it at the threshold (0.5). q11 answered on the second try but wrongly (it says the opposite of the figure's "No Retrieval" example; the judge also gave 0.25). Conservative count: **+2 certain, +1 borderline.**
  - All 8 "not in the document" questions went to the second try and were refused with 10 chunks too: the extra context did not lead to inventions.
  - Answerable questions refused on the second try too: q08, q09, q13, q15 (evidence not in the top 10) and q25, q32, q45 (evidence in the context, the 4B's limit, D53).
- **Cost:** The second try is one more LLM call on questions that got a refusal (median ~14 s). The latency comparison is between runs on different days; even among the 30 questions with the same first try the medians differ (9.8 vs 12.9 s), so the machine's state also plays a role. The extra cost per refusal is certain; the difference in the overall median is approximate.
- **Decision:** The graph brings a measured gain (+3, no losses, correct refusals and invented labels unchanged). It can be used in the eval with `--graph`; CLI: `uv run python -m app.graph`. Whether it becomes the default for the API and the UI is a separate decision.
- **Limits:** Single run, single judge; q31 is at the threshold. The extra context is a fixed 10; no other value was tried.
- **Made the default (same day):** `ANSWER_FLOW` setting (`graph` | `chain`, default `graph`). The CLI (`app.ask`), the API and the answer eval follow the same setting (`app.graph.build_answerer`). The `--graph` flag in the eval was removed: just as the fast eval measures `RETRIEVER`, the answer eval measures the flow the system uses. For comparisons with old (chain) results and for `--oracle`, `ANSWER_FLOW=chain`.
  - An `attempts` field was added to the API response (2: an answer from the second try); the UI shows it with a note. Tried by hand in the API (q36): `attempts: 2`, 10 sources, a correct answer, 25 s.
  - Rationale: a measured gain (+3, no losses), correct refusals and invented labels unchanged; the cost is only one extra LLM call on questions that got a refusal.

### D57. Split tables: pieces repeat only the caption's title, padding collapsed
- **Context:** The evidence of q08 and q09 was not near the top in any search branch (q08: ranks 14–32). Self-RAG's Table 2 had been split into **22 pieces**, each with **one row**.
  - Measured with the e5 tokenizer (`self_rag-0042`): caption 145, header row 155, separator 56, data row 50 tokens. ~90% of the piece is repeated text; the 22 embeddings are nearly identical.
  - The hyphen and space padding is smaller than I guessed: e5's tokenizer merges runs of hyphens, and collapsing reduces table tokens by only 6%. The real cost is the full caption repeated in every piece.
  - The previous rule shortened the caption only if it exceeded half the budget (200 tokens) (D24, ARES Table 1); the 145-token caption was repeated in full.
- **Change (`ingest/chunk.py`):**
  - In every split table, the pieces repeat only the caption's title ("Table 2: Overall experiment results on six tasks."); the full caption is indexed once, as a separate chunk. `short_caption` now also recognizes the first sentence.
  - The padding of table rows is collapsed (`compact_table`: `|------|` → `|---|`, multiple spaces → one). Caption lines are not touched. Since the evidence quotes are matched with normalized whitespace, the eval set was not affected (`check_evidence`: 49/49, split quotes 0).
- **Result (chunks):** 1,734 → 1,676 chunks, table chunks 412 → 354; Self-RAG Table 2: 22 → 8 pieces.
  - Side gain: chunks over 400 tokens 36 → 4. Before, 4 ARES table pieces exceeded 512 with the `passage:` prefix and were **silently truncated** by the embedding model (up to 545 tokens); now the largest is 485 and none is truncated.
- **Measurement 1 — search** (fast eval, 41 questions, stored translations, depth 20, multilingual-e5-small, M4):

| hybrid_en | Before (1,734 chunks) | After (1,676 chunks) |
|---|---|---|
| Evidence recall@5 | 0.593 | **0.642** |
| Evidence recall@10 | 0.715 | 0.740 |
| Page Recall@5 / MRR | 0.780 / 0.539 | 0.829 / 0.543 |
| Table / figure (ev@5) | 0.65 / 0.38 | 0.75 / 0.50 |

  - Gained: q08 (0/2 → 1/2), q31, q36. Lost: q25 (1/2 → 0/2).
  - The other retrievers were measured again too (README table); the ranking did not change, the default is the best.
- **Measurement 2 — answers** (graph, qwen3:4b-instruct; judge gemma3:12b):
  - Judge: 32/41 → 33/41; correct refusals 8/8, invented labels 0, no losses. Questions that got a second try 19 → 16.
  - **Read by hand: no gain.** The only change is q08: the Ret-ChatGPT value is right (50.8), but for Self-RAG 13B it writes 70.1 instead of 55.8. The judge gave 0.5; it is generous with numbers (like q32 in D53). The evidence now enters the context, but reading the table from the right row/column is the 4B's limit (D48, D53).
- **Decision:** The change stays: search clearly improved, no answer was lost, and the silent truncation is gone. The CI thresholds were raised to the new measurement: `--min-recall5 0.80`, `--min-evidence5 0.61` (about one question below). The CI chunk file was regenerated (`eval/ci_data.json`, tag `ci-data-29be0afff4c2`).
- **Note (file names):** The names of results taken with the new chunks differ from the old ones only by a `_2` suffix (same day, same options); the chunk count is in the file's `corpus` field (1,676). The chunk version does not go into the file name; this is a gap.
- **Limits:** Single run. q09 is still not solved: the pieces of Table 13 (Recall@20) are ahead of Table 2 (Recall@100); this distinction is in the caption, not the header.

### D58. Faithfulness of the current default; the judge is deterministic
- **Context:** Faithfulness and answer relevancy had been measured only on 11-26, with the then default `dense_tr_bm25_en` (D39). After D40, since decisions were made on correctness and faithfulness takes ~1.5 hours with the local judge, all runs used only `--metrics answer_accuracy`. It was not a deliberate "let's not measure it" decision; it was a gap. Meanwhile the default changed: `hybrid_en` (D46), the graph flow (D56), new chunks (D57). The invention rate of the current system was unknown; the invented-label count (0) checks only the labels, not the content of the claims.
- **Measurement:** `eval.full` with three measures, on the graph answers of D57 (1,676 chunks, qwen3:4b-instruct, judge gemma3:12b, M4 MacBook Air; 94 min).

| | Value |
|---|---|
| Faithfulness (35 answers; refusals are not scored) | **0.955** |
| Table / single page / comparison / figure | 0.861 · 0.978 · 0.940 · 1.000 |
| Answer relevancy | 0.883 |
| Answer accuracy ≥ 0.5 | 33/41 (mean 0.537) |

  - For comparison, the 11-26 measurement: faithfulness 0.910, relevancy 0.877 (30 answers, a different retriever, the chain, the old chunks). The conditions differ; a direct comparison is approximate.
- **The 5 answers with faithfulness < 1 were read:**
  - q08 (0.5): "70.1" instead of 55.8 for Self-RAG 13B. The answer accuracy judge had passed it with 0.5 (D57); faithfulness caught it.
  - q14 (0.78): E5's CCPairs is described as "a small visual dataset"; "visual" is not in the context.
  - q39 (0.8): E5's data source is also attributed to Contriever (mixing up two papers, the error type of D31).
  - q44 (0.67): "ReAct is better than CoT"; in the table 27.4 < 29.4 (a misreading known since D38).
  - q02 (0.67): The answer is incomplete but not wrong; the low score is partly the judge's strictness.
  - So 4 of the 5 really contain a claim that is not in the context. **The two measures complement each other:** answer accuracy catches correctness, faithfulness catches inventions (q08 shows both sides).
- **The judge is deterministic (new finding):** The same answers file was scored twice (only answer accuracy in D57, three measures here); answer accuracy is exactly the same on 41 of 41 questions (temperature 0).
  - **Correction:** In D51 and D52, q23's swing was written as "the judge's borderline noise". More precisely: the judge gives the same score to the same input; the ±1-question swing arises around the threshold when the answer text changes slightly from run to run (e.g. a difference in context or translation). The "±1 question in a single run" warning still holds; its source is different.
- **Decision:** The faithfulness and relevancy numbers of the current default were written into the READMEs. From now on the full eval (three measures) runs when the default flow changes; for intermediate trials answer accuracy alone is enough.
- **Limits:** A single judge; faithfulness only on the 35 questions that got an answer. The judge can be wrong too (q22 in D39).

### D59. Code license: MIT
- **Decision:** The code is shared under the MIT license (`LICENSE`, `license = "MIT"` in `pyproject.toml`). The copyright line uses the GitHub username.
- **Why:** A public repo without a license is legally "all rights reserved": the code can be read but not reused. MIT is short and permissive; the most common in the Python ecosystem.
  - Alternatives: Apache-2.0 (an explicit patent grant, a long text; no practical difference for this project), GPL-3.0 (requires derivative work to be open as well; discourages use).
  - Compatible with the dependencies: the libraries used are permissively licensed (Docling and LangChain MIT, the Qdrant client Apache-2.0). PyMuPDF, which is AGPL, had not been chosen anyway (D16).
- **The papers are out of scope:** The license covers only the code. The papers and the chunk file derived from them stay CC BY 4.0; the attribution is in `data/SOURCES.md` and in the `NOTICE.md` of the CI release (D42). The READMEs state this distinction explicitly.
