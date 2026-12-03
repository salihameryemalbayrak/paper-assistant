"""Answer a question from the papers with cited sources (retrieval-augmented generation).

Chain (LangChain Expression Language):

    question ─┬─ to query ─► {tr, en} ─► retriever ─► docs ─┐
              └─ passthrough ─────────────────────► question ─┴─► context ─► prompt ─► LLM

"to query" translates the question (TR -> EN) only for retrievers that use English
branches (app.retrieval); otherwise the query is just {"tr": question}.

The result keeps the retrieved docs next to the answer, so the sources can be shown and
the citations in the answer can be checked against them.

Usage:
    uv run python -m app.ask "Ragas bir RAG sistemini hangi boyutlarda değerlendirir?"
"""

import re
import sys
import time
from collections.abc import Sequence
from operator import itemgetter
from typing import Any

from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable, RunnableLambda, RunnableParallel, RunnablePassthrough

from app.truecase import truecase

NOT_FOUND = "Dokümanda bulamadım."

# English instructions: small models follow them more reliably; the answer is in Turkish.
SYSTEM_PROMPT = """You answer questions about research papers using ONLY the context below.

Rules:
1. Use only facts stated in the context. Do not add outside knowledge.
2. After every claim, cite its source: copy the label in square brackets exactly as it \
appears above the passage, for example [ragas, s.3, §3].
3. If the context does not contain the answer, reply with exactly this sentence and \
nothing else: {not_found}
4. Write the answer in Turkish. Keep direct quotes, technical terms and names in their \
original language.
5. Be concise.

Context:
{context}"""

# v2 (D53): the small model read rules 1 and 3 above as "refuse unless the answer is
# written out": it refused differences and ratios of numbers that were in the context
# (q25, q32, q45) and comparisons spread over two passages (q15). v2 allows deriving the
# answer from the context and narrows the refusal to missing facts.
SYSTEM_PROMPT_V2 = """You answer questions about research papers using ONLY the context below.

Rules:
1. Base every statement on the context. Do not add outside knowledge.
2. You may combine facts from several passages and compute simple results (differences, \
ratios) from numbers in the context. Show the numbers you used.
3. Tables are written in Markdown: read a value by its row and its column header.
4. After every claim, cite its source: copy the label in square brackets exactly as it \
appears above the passage, for example [ragas, s.3, §3].
5. If the facts needed for the answer are not in the context, reply with exactly this \
sentence and nothing else: {not_found}
Facts you can derive by rule 2 count as being in the context.
6. Write the answer in Turkish. Keep direct quotes, technical terms and names in their \
original language.
7. Be concise.

Context:
{context}"""

PROMPTS = {
    version: ChatPromptTemplate.from_messages(
        [("system", system), ("human", "{question}")]
    ).partial(not_found=NOT_FOUND)
    for version, system in {"v1": SYSTEM_PROMPT, "v2": SYSTEM_PROMPT_V2}.items()
}
PROMPT = PROMPTS["v1"]

# "3.2 Training" -> "3.2", "A Appendix" -> "A"
_SECTION_NUMBER = re.compile(r"^((?:\d+|[A-Z])(?:\.\d+)*)\.?\s")
# a bracket that contains a page reference: [ragas, s.3, §3]
_CITATION = re.compile(r"\[([^\[\]]*\bs\.\s?\d[^\[\]]*)\]")


def citation_label(metadata: dict[str, Any]) -> str:
    """[short_name, s.page, §section] for a chunk, e.g. [ragas, s.2–3, §3]."""
    pages = metadata["pages"]
    parts = [metadata["paper"], f"s.{pages[0]}" if len(pages) == 1 else f"s.{pages[0]}–{pages[-1]}"]
    section = metadata["section"]
    if match := _SECTION_NUMBER.match(section):
        parts.append(f"§{match.group(1)}")
    elif section:
        parts.append(f"§{section}")
    return "[" + ", ".join(parts) + "]"


def format_docs(docs: Sequence[Document]) -> str:
    """The context block: each chunk's original text under its citation label."""
    return "\n\n".join(f"{citation_label(d.metadata)}\n{d.metadata['text']}" for d in docs)


def _normalize_label(label: str) -> str:
    """Collapse whitespace; write page ranges with an en dash (s.2-3 -> s.2–3)."""
    label = re.sub(r"(s\.\s?\d+)\s?-\s?(\d+)", r"\1–\2", label)
    return re.sub(r"\s+", " ", label).strip()


def extract_citations(answer: str) -> list[str]:
    """Citation labels in the answer; "[a, s.1; b, s.2]" counts as two labels."""
    labels = []
    for inner in _CITATION.findall(answer):
        labels += [f"[{_normalize_label(part)}]" for part in inner.split(";") if part.strip()]
    return labels


def check_citations(answer: str, docs: Sequence[Document]) -> list[str]:
    """Labels cited in the answer that were not in the context: invented sources."""
    given = {_normalize_label(citation_label(d.metadata)) for d in docs}
    return [label for label in extract_citations(answer) if label not in given]


def answer_kind(answer: str) -> str:
    """ "refusal": only the fixed sentence; "partial": content plus the sentence
    (the model answered part of the question); "answer": no refusal sentence."""
    if NOT_FOUND not in answer:
        return "answer"
    rest = answer.replace(NOT_FOUND, "").strip(" \n.")
    return "partial" if rest else "refusal"


def build_search_chain(
    retriever: Runnable,
    translator: Runnable[str, str] | None = None,
    vocab: dict[str, str] | None = None,
) -> Runnable:
    """question -> {"question", "query", "docs"}: the search half of the answer chain.

    Shared by the answer chain below and the MCP server (app.mcp_server), which returns
    the docs and leaves the answer to the client's own model.

    vocab (app.truecase): names typed in lowercase get their usual spelling before
    translation, search and the prompt ("qlora" -> "QLoRA", D47).
    """
    # run_name: readable step names in traces (Langfuse) instead of RunnableSequence etc.
    to_query = (
        RunnableParallel(tr=RunnablePassthrough(), en=translator)
        if translator
        else RunnableLambda(lambda question: {"tr": question})
    ).with_config(run_name="query")
    retrieve = (itemgetter("query") | retriever).with_config(run_name="retrieve")
    chain = RunnableParallel(question=RunnablePassthrough(), query=to_query).assign(docs=retrieve)
    if vocab:
        chain = (
            RunnableLambda(lambda q: truecase(q, vocab)).with_config(run_name="truecase") | chain
        )
    return chain


def build_chain(
    retriever: Runnable,
    llm: BaseChatModel,
    translator: Runnable[str, str] | None = None,
    vocab: dict[str, str] | None = None,
    prompt_version: str = "v1",
) -> Runnable:
    """question -> {"question", "query", "docs", "answer"}.

    prompt_version: a key of PROMPTS (PROMPT_VERSION in app.config).
    """
    answer = build_generate(llm, prompt_version)
    return build_search_chain(retriever, translator, vocab).assign(answer=answer)


def build_generate(llm: BaseChatModel, prompt_version: str = "v1") -> Runnable:
    """{"question", "docs"} -> answer text. Shared by the chain above and app.graph."""
    to_prompt_inputs = RunnableLambda(
        lambda x: {"context": format_docs(x["docs"]), "question": x["question"]}
    ).with_config(run_name="format_context")
    chain = to_prompt_inputs | PROMPTS[prompt_version] | llm | StrOutputParser()
    return chain.with_config(run_name="generate")


def build_components(settings: Any, k: int | None = None) -> tuple[Runnable, Runnable | None]:
    """(retriever, translator) as configured in app.config; translator None if unused.

    k: chunks the retriever returns; default CONTEXT_K from the settings (app.config).

    One place for the CLI, the API (app.api) and the MCP server (app.mcp_server).
    """
    from app.llm import get_chat_model
    from app.retrieval import build_retriever, needs_translation
    from app.translate import build_translator

    s = settings
    retriever = build_retriever(
        s.retriever, k or s.context_k, reranker=s.reranker, candidates=s.rerank_candidates,
        depth=s.retrieval_depth, bm25_weight=s.bm25_weight,
    )  # fmt: skip
    translator = (
        build_translator(get_chat_model(s, s.translate_model or None))
        if needs_translation(s.retriever, s.reranker)
        else None
    )
    return retriever, translator


def main() -> None:
    from app.config import get_settings
    from app.graph import build_answerer
    from app.tracing import flush, get_callbacks, trace_config

    question = " ".join(sys.argv[1:]).strip()
    if not question:
        sys.exit('usage: uv run python -m app.ask "soru"')

    settings = get_settings()
    chain = build_answerer(settings)  # ANSWER_FLOW: graph (default) or chain

    callbacks = get_callbacks(settings)
    config = trace_config(callbacks, name="ask", tags=[settings.retriever, settings.llm_model])
    start = time.perf_counter()
    result = chain.invoke(question, config=config)
    elapsed = time.perf_counter() - start
    flush(settings)

    if "en" in result["query"]:
        print(f"[EN query: {result['query']['en']}]\n")
    print(result["answer"].strip())
    tries = " (ret sonrası ek bağlamla 2. deneme)" if result.get("attempts", 1) > 1 else ""
    print(f"\nKaynaklar (bağlama verilen chunk'lar){tries}:")
    for doc in result["docs"]:
        print(f"  {citation_label(doc.metadata)} {doc.metadata['chunk_id']}")
    if unknown := check_citations(result["answer"], result["docs"]):
        print(f"\nUYARI: bağlamda olmayan kaynak etiketi: {unknown}")
    rerank = f" + rerank {settings.reranker}" if settings.reranker else ""
    models = f"{settings.llm_model} | {settings.retriever}{rerank} | {settings.answer_flow}"
    models += f" | {settings.embedding_model}"
    traced = " | trace: Langfuse" if callbacks else ""
    print(f"\n[{models} | {elapsed:.1f} sn{traced}]")


if __name__ == "__main__":
    main()
