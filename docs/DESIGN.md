# Design summary

This is a short English summary of the main design decisions. The full log, with every
measurement, alternative and dead end, is [`DECISIONS.md`](DECISIONS.md) (Turkish
original: [`DECISIONS.tr.md`](DECISIONS.tr.md));
each section below links to the entries it summarizes (D1, D2, …). Hardware for all
measurements: MacBook Air M4 (16 GB), Ollama; the numbers come from single runs.

## Principles

- **Retrieval, not model size, is the hard part.** A small local model (Qwen3 4B Instruct)
  should give good answers when search, chunking and citations are done well.
- **Eval first.** The questions and their sources were written before the system
  ([D12](DECISIONS.md)). No retrieval or prompt change is kept without a measurement, and a
  result file is never overwritten.
- **Free by default.** Everything runs locally without paid services ([D7](DECISIONS.md)).
- **One OpenAI-compatible interface for every model server.** The code talks only to an
  OpenAI-compatible API; the server and model are environment variables, so models can be
  swapped without code changes ([D2](DECISIONS.md)). Only Ollama was used in practice.

## Data and parsing

- **Corpus:** 18 papers on RAG, retrieval and LLMs, all CC BY 4.0. The license is re-checked
  against arXiv metadata before download; papers without an allowed license are refused
  ([D8](DECISIONS.md), [D9](DECISIONS.md), [D34](DECISIONS.md)).
- **Parser: Docling over PyMuPDF.** Measured on 5 papers (99 pages): PyMuPDF extracted 0 of
  the 4 table rows the eval set relies on (it lost decimal points, e.g. `55.8` → `558`),
  Docling 4 of 4, and found all 5 expected headings (PyMuPDF 4). Docling is ~6× slower, but
  ingest runs once ([D16](DECISIONS.md)). OCR for scanned PDFs is out of scope
  ([D49](DECISIONS.md)).

## Chunking

- A chunk never crosses a section or page boundary, so every chunk can be cited as
  `[paper, p., §section]`. Paragraphs are merged up to ~300 tokens (max 400)
  ([D20](DECISIONS.md)).
- **Sizes are counted with the embedding model's own tokenizer.** A word-based estimate was
  off by up to 1.77× on tables ("0.71" is one word but three tokens) ([D24](DECISIONS.md)).
- **Tables** are kept whole or split into row groups that repeat the header row. Pieces
  repeat only the caption's title; the full caption is indexed once. Before this change,
  one table became 22 near-identical one-row chunks; after it, evidence recall@5 rose from
  0.593 to 0.642 and no chunk exceeds the embedding model's 512-token limit
  ([D57](DECISIONS.md)).
- Figure captions are their own chunks; no vision model runs at query time.

## Retrieval

- **Embedding model: multilingual-e5-small** over bge-m3. Equal accuracy on the first eval
  set, 2× faster queries, ~27× faster indexing, 4.5× smaller ([D25](DECISIONS.md)).
- **Hybrid search with query translation.** Questions are Turkish, papers English, and BM25
  only matches words, so the question is translated (TR → EN) by the LLM. Three branches:
  dense with the Turkish question, dense with the translation, BM25 with the translation;
  fused with Reciprocal Rank Fusion, `Σ 1 / (60 + rank)`, which needs no score
  normalization ([D29](DECISIONS.md)–[D32](DECISIONS.md)).
  - The default was chosen on 20 questions and **reversed on 49**: the three-branch variant
    won on evidence recall and on answers (29/41 vs 26/41) ([D46](DECISIONS.md)).
- **Truecasing:** names typed in lowercase ("qlora") get their usual spelling from a
  vocabulary built from the corpus. With all questions in lowercase, evidence recall@5
  fell from 0.707 to 0.493; truecasing brings it back to 0.707 ([D47](DECISIONS.md)).
- **No reranker by default.** A cross-encoder improved ranking inside the top 5 but did
  not bring new evidence into it (evidence recall@5 0.593 → 0.589 / 0.598) and did not
  increase correct answers ([D33](DECISIONS.md), [D52](DECISIONS.md)).

## Answer generation

- **Model: Qwen3 4B Instruct.** The hybrid "thinking" Qwen3 4B spent up to 2,892 hidden
  tokens (88 s) on "2+2", and thinking could not be reliably turned off through the
  OpenAI-compatible API; the instruct variant answers directly ([D27](DECISIONS.md)).
- **Cited prompt:** answer only from the context, cite the label above each passage, reply
  "Dokümanda bulamadım." when the facts are missing. Cited labels are checked against the
  retrieved chunks; a label that was not in the context is reported ([D26](DECISIONS.md)).
- **Answer flow as a LangGraph graph:** answer from the top 5 chunks; on a full refusal,
  answer once more with the top 10. The branch is a deterministic check of the answer, not
  an LLM decision. Correct answers 29 → 32/41, no question lost, correct refusals 8/8, no
  invented labels; refused questions take one more LLM call ([D56](DECISIONS.md)).
  - Why only on refusals: giving 8 chunks to every question was within noise (30/41) and
    added invented labels and latency ([D52](DECISIONS.md)).
  - Why no router: per-paper search for comparison questions was measured first with a
    perfect (oracle) router; even that upper bound was below the baseline (evidence
    recall@5 0.417 → 0.375; LLM-written sub-queries 0.292) ([D55](DECISIONS.md)).

## Evaluation

- **Eval set:** 49 Turkish questions (single page, table, figure, two-paper comparison,
  not answerable), each tagged by wording (`term`, `paraphrase`, `inference`). 20 were
  checked by hand; the other 29 were drafted by an LLM and verified with verbatim evidence
  quotes that a script finds on the cited pages ([D15](DECISIONS.md), [D35](DECISIONS.md)).
- **Metrics written by hand:** Recall@k and MRR ([D14](DECISIONS.md)), plus **evidence
  recall**: does the sentence or table row the answer needs reach the model? Page-level
  recall counts the right page even when the needed row is missing ([D28](DECISIONS.md),
  [D37](DECISIONS.md), [D51](DECISIONS.md)).
- **Judge:** RAGAS with a local Gemma 3 12B (another model family than the answering
  model). Faithfulness gave full marks to answers that read the wrong table row, so a
  reference-based answer accuracy is the main score; it agreed with hand labels on 37 of
  41 answers ([D39](DECISIONS.md), [D40](DECISIONS.md)). Answers that change a result are
  also read by hand: the judge can be generous with numbers ([D53](DECISIONS.md),
  [D57](DECISIONS.md)). The judge is deterministic: scoring the same answers twice gave the
  same result on 41 of 41 questions ([D58](DECISIONS.md)).
- **Faithfulness of the current default:** 0.955 on the 35 non-refusal answers (answer
  relevancy 0.883). Four of the five answers below 1.0 contain a claim that is not in the
  context; faithfulness catches inventions, answer accuracy catches wrong answers
  ([D58](DECISIONS.md)).
- **Oracle diagnosis:** putting the evidence chunks into the context raised correct answers
  from 29 to 35/41, which split the 12 errors into 7 retrieval, 3 model and 2 both
  ([D51](DECISIONS.md)).
- **Model comparison:** with the same retrieval and context, Qwen2.5 14B got 33/41 (tables
  8/10 vs 3/10) but decodes ~3× slower and needs 9 GB ([D48](DECISIONS.md)).
- **CI:** lint, tests and a fast retrieval eval with a quality gate on every push. The chunk
  file comes from a GitHub Release asset with attribution, since the data is not in git
  ([D42](DECISIONS.md)).

## Measured and dropped

| Idea | Result | |
|---|---|---|
| 8 chunks for every question | 30/41 vs 29/41 (within noise), 2 invented labels | [D52](DECISIONS.md) |
| Prompt allowing arithmetic, narrower refusal rule | 29/41 → 29/41; the refused questions are a 4B limit, the 14B model answers them | [D53](DECISIONS.md) |
| More weight for BM25 in RRF | evidence recall@5 0.593 → 0.480–0.520: chunks found by all branches still win | [D54](DECISIONS.md) |
| Per-paper search for comparisons | below baseline even with an oracle router | [D55](DECISIONS.md) |

## License

The code is MIT-licensed; the papers and the chunk file derived from them stay CC BY 4.0, with
attribution in `data/SOURCES.md` ([D59](DECISIONS.md)).

## Serving

- FastAPI with the chain built once at startup ([D43](DECISIONS.md)); a Streamlit page that
  is a thin client of the API ([D44](DECISIONS.md)).
- Docker: one Dockerfile with API and UI targets; on a Mac the LLM runs on the host because
  containers get no GPU there ([D45](DECISIONS.md)).
- Tracing with a self-hosted Langfuse through LangChain callbacks; without keys nothing is
  sent ([D41](DECISIONS.md)).
- The hybrid search is also an MCP server, checked with MCP Inspector and Claude Desktop
  ([D50](DECISIONS.md)).
