"""MCP server, called through a real MCP client connected in-process (no subprocess,
no Qdrant, no LLM): the retriever and the translator are fakes."""

import json

import pytest
from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda
from mcp import Client

from app.ask import build_search_chain
from app.mcp_server import MAX_K, Paper, create_server

pytestmark = pytest.mark.anyio


def doc(paper: str, page: int, n: int) -> Document:
    return Document(
        page_content=f"chunk {n}",
        metadata={
            "paper": paper,
            "pages": [page],
            "section": "3 QLoRA Finetuning",
            "chunk_id": f"{paper}-{n}",
            "text": f"Original text of chunk {n}.",
        },
    )


DOCS = [doc("qlora", 4, n) for n in range(MAX_K)]
PAPERS = [Paper(short_name="qlora", title="QLoRA", arxiv_id="2305.14314v1", url="u")]


def make_server(seen: list):
    def retrieve(query: dict) -> list[Document]:
        seen.append(query)
        return DOCS

    chain = build_search_chain(
        RunnableLambda(retrieve),
        translator=RunnableLambda(lambda q: "How does QLoRA reduce memory?"),
        vocab={"qlora": "QLoRA"},
    )
    return create_server(lambda: chain, lambda: PAPERS)


async def test_lists_search_tool_with_schema_from_type_hints():
    async with Client(make_server([])) as client:
        tools = {t.name: t for t in (await client.list_tools()).tools}
    schema = tools["search"].input_schema
    assert schema["required"] == ["question"]
    assert schema["properties"]["k"]["maximum"] == MAX_K


async def test_search_returns_cited_passages():
    seen: list = []
    async with Client(make_server(seen)) as client:
        result = await client.call_tool("search", {"question": "qlora belleği nasıl azaltıyor?"})
    assert not result.is_error
    out = result.structured_content
    # truecased before translation and search; Turkish characters kept as typed
    assert out["question"] == "QLoRA belleği nasıl azaltıyor?"
    assert seen == [{"tr": "QLoRA belleği nasıl azaltıyor?", "en": "How does QLoRA reduce memory?"}]
    assert out["query_en"] == "How does QLoRA reduce memory?"
    assert len(out["passages"]) == 5  # default k
    first = out["passages"][0]
    assert first["label"] == "[qlora, s.4, §3]"
    assert first["text"] == "Original text of chunk 0."
    assert first["url"] == "https://arxiv.org/pdf/2305.14314v1#page=4"


async def test_k_slices_the_ranked_list():
    async with Client(make_server([])) as client:
        result = await client.call_tool("search", {"question": "q", "k": 2})
    ids = [p["chunk_id"] for p in result.structured_content["passages"]]
    assert ids == ["qlora-0", "qlora-1"]


@pytest.mark.parametrize("args", [{"question": ""}, {"question": "q", "k": MAX_K + 1}])
async def test_invalid_arguments_are_rejected(args):
    async with Client(make_server([])) as client:
        result = await client.call_tool("search", args)
    assert result.is_error


async def test_papers_resource():
    async with Client(make_server([])) as client:
        result = await client.read_resource("papers://list")
    papers = json.loads(result.contents[0].text)
    assert papers[0]["short_name"] == "qlora"
