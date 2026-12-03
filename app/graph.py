"""Answer with one more try on refusal, as a LangGraph state graph (DECISIONS D56).

    START ─► retrieve ─► answer ─► refusal on the first try? ── no ──► END
                           ▲                 │ yes
                           └──── expand ◄────┘

- retrieve: the same search as app.ask (truecase, translation, hybrid retrieval), but it
  keeps EXPAND_K chunks; the first answer sees only the top context_k of them.
- answer: the same prompt and LLM as app.ask (build_generate).
- after_answer: deterministic (answer_kind), no LLM decides. A refusal on the first try
  goes to expand; anything else ends the graph.
- expand: the context grows to all EXPAND_K chunks (ranks 6-10 added), then the model
  answers once more. No new query: queries written by the 4B model made retrieval worse
  (D55).

Why only on refusals: giving 8 chunks to every question brought evidence from ranks 6-10
(q12, q31, q36), but cost invented labels and latency on all questions (D52).

LangGraph terms: the state (State below) is a dict every node reads; a node returns only
the keys it changes, and LangGraph merges them into the state. Edges fix the order; a
conditional edge calls a function on the state to pick the next node.

Usage:
    uv run python -m app.graph "soru"
"""

import sys
import time
from typing import Any, TypedDict

from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import Runnable, RunnableLambda
from langgraph.graph import END, START, StateGraph

from app.ask import answer_kind, build_generate, build_search_chain

# Chunks kept for the second try: D52 found the missed evidence at fused ranks 6-10.
EXPAND_K = 10


class State(TypedDict, total=False):
    question: str  # truecased (app.truecase)
    query: dict[str, str]  # {"tr", "en"} as searched
    candidates: list[Document]  # the top EXPAND_K chunks
    docs: list[Document]  # the context of the latest answer
    answer: str
    attempts: int  # answers generated: 1, or 2 after expand


def build_graph(
    retriever: Runnable,
    llm: BaseChatModel,
    translator: Runnable[str, str] | None = None,
    vocab: dict[str, str] | None = None,
    prompt_version: str = "v1",
    context_k: int = 5,
) -> Runnable:
    """question -> {"question", "query", "docs", "answer", "attempts", "candidates"}.

    The same input and output keys as app.ask.build_chain, so the eval and the API can
    use either. retriever must return EXPAND_K chunks (more than context_k).
    """
    search = build_search_chain(retriever, translator, vocab)
    generate = build_generate(llm, prompt_version)

    def retrieve(state: State) -> State:
        out = search.invoke(state["question"])
        return {
            "question": out["question"],
            "query": out["query"],
            "candidates": out["docs"],
            "docs": out["docs"][:context_k],
            "attempts": 0,
        }

    def answer(state: State) -> State:
        text = generate.invoke({"question": state["question"], "docs": state["docs"]})
        return {"answer": text, "attempts": state["attempts"] + 1}

    def expand(state: State) -> State:
        return {"docs": state["candidates"]}

    def after_answer(state: State) -> str:
        # Only a full refusal: a partial answer already used the context it had.
        refused = answer_kind(state["answer"].strip()) == "refusal"
        more = len(state["candidates"]) > len(state["docs"])
        return "expand" if refused and more and state["attempts"] == 1 else END

    graph = StateGraph(State)
    graph.add_node("retrieve", retrieve)
    graph.add_node("answer", answer)
    graph.add_node("expand", expand)
    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "answer")
    graph.add_conditional_edges("answer", after_answer, ["expand", END])
    graph.add_edge("expand", "answer")
    compiled = graph.compile(name="answer_graph")
    # a plain question in, like build_chain; the graph's input is the state
    return RunnableLambda(lambda question: {"question": question}) | compiled


def build_answerer(settings: Any, flow: str | None = None) -> Runnable:
    """question -> {"question", "query", "docs", "answer", ...}, as configured.

    flow: "graph" or "chain"; default ANSWER_FLOW from the settings. One place for the
    CLI (app.ask, app.graph) and the API (app.api).
    """
    from app.ask import build_chain, build_components
    from app.llm import get_chat_model
    from app.truecase import load_vocabulary

    s = settings
    flow = flow or s.answer_flow
    llm, vocab = get_chat_model(s), load_vocabulary()
    if flow == "graph":
        retriever, translator = build_components(s, EXPAND_K)
        return build_graph(retriever, llm, translator, vocab, s.prompt_version, s.context_k)
    retriever, translator = build_components(s)
    return build_chain(retriever, llm, translator, vocab, s.prompt_version)


def main() -> None:
    from app.ask import check_citations, citation_label
    from app.config import get_settings
    from app.tracing import flush, get_callbacks, trace_config

    question = " ".join(sys.argv[1:]).strip()
    if not question:
        sys.exit('usage: uv run python -m app.graph "soru"')

    settings = get_settings()
    graph = build_answerer(settings, "graph")  # this CLI always runs the graph
    callbacks = get_callbacks(settings)
    config = trace_config(callbacks, name="graph", tags=["graph", settings.llm_model])
    start = time.perf_counter()
    result = graph.invoke(question, config=config)
    elapsed = time.perf_counter() - start
    flush(settings)

    print(result["answer"].strip())
    print(f"\nKaynaklar ({len(result['docs'])} chunk, {result['attempts']}. deneme):")
    for doc in result["docs"]:
        print(f"  {citation_label(doc.metadata)} {doc.metadata['chunk_id']}")
    if unknown := check_citations(result["answer"], result["docs"]):
        print(f"\nUYARI: bağlamda olmayan kaynak etiketi: {unknown}")
    print(f"\n[{settings.llm_model} | graph | {elapsed:.1f} sn]")


if __name__ == "__main__":
    main()
