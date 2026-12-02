from langchain_core.documents import Document

from eval.dataset import SourceRef
from eval.retrieval_metrics import recall_at_k
from eval.run import to_hit, unique_path


def test_hit_covers_every_page_of_the_chunk():
    doc = Document(page_content="...", metadata={"paper": "ragas", "page": 2, "pages": [2, 3]})

    hit = to_hit(doc)

    assert hit == {SourceRef(paper="ragas", page=2), SourceRef(paper="ragas", page=3)}
    # a question whose answer is on page 3 counts this chunk as relevant
    assert recall_at_k([hit], [SourceRef(paper="ragas", page=3)], k=1) == 1.0


def test_unique_path_never_overwrites(tmp_path):
    first = tmp_path / "2026-11-25_dense.json"
    assert unique_path(first) == first
    first.write_text("{}")
    assert unique_path(first).name == "2026-11-25_dense_2.json"
    (tmp_path / "2026-11-25_dense_2.json").write_text("{}")
    assert unique_path(first).name == "2026-11-25_dense_3.json"


def test_quality_gate_reports_only_failed_thresholds():
    from eval.run import quality_gate

    result = {"metrics": {"all": {"recall@5": 0.70}},
              "evidence": {"all": {"evidence_recall@5": 0.60}}}  # fmt: skip
    assert quality_gate(result, None, None) == []
    assert quality_gate(result, 0.65, 0.55) == []
    assert quality_gate(result, 0.74, 0.55) == ["recall@5 0.700 < 0.74"]


def test_percentile_nearest_rank():
    from eval.run import percentile

    values = [float(v) for v in range(1, 21)]  # 1..20
    assert percentile(values, 50) == 10.0
    assert percentile(values, 95) == 19.0
    assert percentile([7.0], 95) == 7.0


def _chunk(cid: str, paper: str, text: str):
    from ingest.chunk import Chunk

    return Chunk(id=cid, paper=paper, page=1, pages=[1], section="1 Intro", type="text",
                 text=text, search_text=text)  # fmt: skip


def _item(quotes: list[tuple[str, str]]):
    from eval.dataset import EvalItem

    return EvalItem(
        id="q99", type="single_page", phrasing="term", question="Soru?", answer="Cevap",
        sources=[{"paper": p, "page": 1} for p in sorted({p for p, _ in quotes})],
        evidence=[{"paper": p, "page": 1, "quote": q} for p, q in quotes],
    )  # fmt: skip


def test_oracle_docs_picks_the_chunk_of_each_quote_once():
    from eval.run import oracle_docs

    chunks = [
        _chunk("a-1", "a", "Nothing here."),
        _chunk("a-2", "a", "The   answer is 42 and   it is İSTANBUL."),  # whitespace, case
        _chunk("b-1", "b", "The answer is 42 and it is istanbul, too."),  # other paper
        _chunk("a-3", "a", "Second fact: seven days a week."),
    ]
    item = _item([("a", "the answer is 42 and it is istanbul"),
                  ("a", "Second fact: seven days a week"),
                  ("a", "The answer is 42 and it")])  # same chunk again  # fmt: skip

    assert [d.metadata["chunk_id"] for d in oracle_docs(item, chunks)] == ["a-2", "a-3"]


def test_with_oracle_puts_evidence_first_and_keeps_k():
    from langchain_core.runnables import RunnableLambda

    from eval.run import with_oracle

    def doc(cid: str) -> Document:
        return Document(page_content=cid, metadata={"chunk_id": cid})

    retriever = RunnableLambda(lambda q: [doc("r1"), doc("o1"), doc("r2"), doc("r3")])
    wrapped = with_oracle(retriever, {"Soru?": [doc("o1"), doc("o2")]}, k=4)

    ids = [d.metadata["chunk_id"] for d in wrapped.invoke({"tr": "Soru?", "en": "Q?"})]
    assert ids == ["o1", "o2", "r1", "r2"]  # oracle first, o1 not repeated, cut at k
    # a question without evidence (e.g. unanswerable) gets the plain retrieval
    plain = [d.metadata["chunk_id"] for d in wrapped.invoke({"tr": "Başka?"})]
    assert plain == ["r1", "o1", "r2", "r3"]
