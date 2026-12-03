"""Tests for the answer graph. A fake LLM and a fake retriever: no Ollama, no Qdrant."""

from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda

from app.ask import NOT_FOUND
from app.graph import EXPAND_K, build_graph


def chunk(i: int) -> Document:
    return Document(
        page_content=f"chunk {i}",
        metadata={"paper": "ragas", "page": i, "pages": [i], "section": "3 Method",
                  "text": f"Metin {i}: ışık, ölçüm.", "chunk_id": f"ragas-{i:04d}"},
    )  # fmt: skip


def fake_llm(replies: list[str], seen: list[int]) -> RunnableLambda:
    """Replies in order; records how many chunks each prompt's context held."""

    def reply(prompt) -> str:
        seen.append(prompt.to_messages()[0].content.count("Metin "))
        return replies[len(seen) - 1]

    return RunnableLambda(reply)


def run(replies: list[str], n_chunks: int = EXPAND_K) -> tuple[dict, list[int]]:
    seen: list[int] = []
    retriever = RunnableLambda(lambda query: [chunk(i) for i in range(1, n_chunks + 1)])
    graph = build_graph(retriever, fake_llm(replies, seen), context_k=5)
    return graph.invoke("Ragas neyi ölçer?"), seen


def test_an_answer_on_the_first_try_ends_the_graph():
    out, seen = run(["Cevap [ragas, s.1, §3]."])
    assert seen == [5]  # one LLM call, with the top 5 chunks
    assert out["attempts"] == 1
    assert len(out["docs"]) == 5
    assert out["answer"] == "Cevap [ragas, s.1, §3]."
    assert out["query"] == {"tr": "Ragas neyi ölçer?"}


def test_a_refusal_gets_one_more_try_with_all_chunks():
    out, seen = run([NOT_FOUND, "Cevap [ragas, s.7, §3]."])
    assert seen == [5, EXPAND_K]
    assert out["attempts"] == 2
    assert [d.metadata["chunk_id"] for d in out["docs"]][-1] == f"ragas-{EXPAND_K:04d}"
    assert out["answer"] == "Cevap [ragas, s.7, §3]."


def test_at_most_one_more_try():
    out, seen = run([NOT_FOUND, NOT_FOUND, "never asked"])
    assert seen == [5, EXPAND_K]
    assert out["answer"] == NOT_FOUND


def test_a_partial_answer_is_not_retried():
    out, seen = run([f"Kısmen: X [ragas, s.1, §3]. {NOT_FOUND}"])
    assert seen == [5]
    assert out["attempts"] == 1


def test_no_retry_when_there_are_no_more_chunks():
    out, seen = run([NOT_FOUND, "never asked"], n_chunks=3)
    assert seen == [3]
    assert out["answer"] == NOT_FOUND
