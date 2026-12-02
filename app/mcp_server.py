"""MCP server: the paper search as a tool any MCP client can call.

MCP (Model Context Protocol) splits an LLM app in two:

    MCP client (has the LLM)  ──JSON-RPC──►  MCP server (has the tools; no LLM)
    MCP Inspector, an agent,                  this file: search + paper list
    a desktop or IDE app

The client lists the server's tools (name, description, JSON Schema of the arguments,
all generated from the type hints below), its model decides when to call one, and the
server runs it and returns the result. Here the server only searches: it returns cited
passages and the client's own model writes the answer. That is why no LLM prompt lives
here; the only LLM call is the TR -> EN query translation the hybrid retriever needs.

Exposed:
    tool     search(question, k)  the same pipeline as app.ask (truecase, translation,
                                  hybrid retrieval) minus the answer step
    resource papers://list        the corpus: short name, title, arXiv id, PDF link

Transport: stdio. The client starts this file as a subprocess and talks over its
stdin/stdout. While serving, the SDK diverts other writes to stdout (our progress
prints) to stderr so they cannot corrupt the protocol.

Usage:
    uv run python -m app.mcp_server            # stdio server, for an MCP client
    uv run mcp dev app/mcp_server.py           # MCP Inspector in the browser (needs Node)
"""

from collections.abc import Callable
from functools import cache
from typing import Annotated, Any

from langchain_core.documents import Document
from langchain_core.runnables import Runnable
from mcp.server import MCPServer
from pydantic import BaseModel, Field

from app.ask import citation_label

MAX_K = 10  # the retriever is built once with this k; smaller k values are slices of it
ARXIV_ABS = "https://arxiv.org/abs/{arxiv_id}"
ARXIV_PDF = "https://arxiv.org/pdf/{arxiv_id}#page={page}"


class Passage(BaseModel):
    """One retrieved chunk, under the label an answer should cite."""

    label: str = Field(description='Citation label, e.g. "[qlora, s.4, §3]"')
    paper: str
    pages: list[int]
    section: str
    chunk_id: str
    text: str
    url: str | None = Field(description="The paper's PDF opened at the passage's first page")


class SearchResult(BaseModel):
    question: str  # after truecasing ("qlora" -> "QLoRA")
    query_en: str | None  # the English translation the keyword search used, if any
    passages: list[Passage]  # best first


class Paper(BaseModel):
    short_name: str  # the name used in citation labels
    title: str
    arxiv_id: str
    url: str


def to_passages(docs: list[Document], arxiv_ids: dict[str, str]) -> list[Passage]:
    passages = []
    for d in docs:
        m = d.metadata
        arxiv_id = arxiv_ids.get(m["paper"])
        passages.append(
            Passage(
                label=citation_label(m),
                paper=m["paper"],
                pages=m["pages"],
                section=m["section"],
                chunk_id=m["chunk_id"],
                text=m["text"],
                url=ARXIV_PDF.format(arxiv_id=arxiv_id, page=m["pages"][0]) if arxiv_id else None,
            )
        )
    return passages


def create_server(
    search_chain: Callable[[], Runnable], papers: Callable[[], list[Paper]]
) -> MCPServer:
    """Factories, not objects: the embedding model loads on the first search, not when a
    client merely starts the server and lists its tools. Tests pass fakes."""
    mcp = MCPServer(
        "paper-assistant",
        # The SDK configures the root logger; at INFO every HTTP request to Qdrant, Ollama
        # and the Hugging Face Hub is logged (to stderr). Warnings and errors still show.
        log_level="WARNING",
        instructions=(
            "Search a corpus of open-access AI/RAG research papers. Questions may be in "
            "Turkish or English. Cite passages with their label, e.g. [qlora, s.4, §3]. "
            "If no passage supports an answer, say so instead of guessing."
        ),
    )
    chain = cache(search_chain)
    paper_list = cache(papers)

    @mcp.tool()
    def search(
        question: Annotated[str, Field(min_length=1, max_length=1000)],
        k: Annotated[int, Field(ge=1, le=MAX_K)] = 5,
    ) -> SearchResult:
        """Hybrid search (dense + BM25, fused with RRF) over the paper corpus.

        Returns the k best passages with citation labels, best first. A Turkish
        question is also translated to English for the keyword search.
        """
        out: dict[str, Any] = chain().invoke(question.strip())
        arxiv_ids = {p.short_name: p.arxiv_id for p in paper_list()}
        return SearchResult(
            question=out["question"],
            query_en=out["query"].get("en"),
            passages=to_passages(out["docs"][:k], arxiv_ids),
        )

    @mcp.resource("papers://list", mime_type="application/json")
    def list_papers() -> list[Paper]:
        """The papers in the corpus (all CC BY licensed, see data/SOURCES.md)."""
        return paper_list()

    return mcp


def real_search_chain() -> Runnable:
    """The search half of app.ask, configured from app.config (.env)."""
    from app.ask import build_components, build_search_chain
    from app.config import get_settings
    from app.truecase import load_vocabulary

    retriever, translator = build_components(get_settings(), MAX_K)
    return build_search_chain(retriever, translator, load_vocabulary())


def real_papers() -> list[Paper]:
    from ingest.download import SOURCES_FILE, parse_sources

    return [
        Paper(
            short_name=s.short_name,
            title=s.title,
            arxiv_id=s.arxiv_id,
            url=ARXIV_ABS.format(arxiv_id=s.arxiv_id),
        )
        for s in parse_sources(SOURCES_FILE.read_text(encoding="utf-8"))
    ]


mcp = create_server(real_search_chain, real_papers)  # the name `mcp dev` looks for

if __name__ == "__main__":
    mcp.run()  # stdio
