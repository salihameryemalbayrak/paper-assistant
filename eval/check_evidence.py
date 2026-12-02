"""Machine verification of eval questions that no human checked (verified=false), and of
the evidence later added to human-verified questions (q01-q20).

The questions and expected answers are drafted by an LLM (Claude). Instead of a human
reading every PDF page, each unverified question carries evidence that is checked here
against the parsed text the system itself sees (data/parsed/<paper>.jsonl):

- evidence: every quote must appear on the cited page (case and whitespace ignored).
  Catches a wrong page, a wrong document and misremembered or invented quotes.
- absent_terms (unanswerable questions): none of the words may appear anywhere in the
  named document.
- every quote should also sit inside one chunk (data/chunks.jsonl); a quote split across
  two chunks can never be found by evidence recall (eval/retrieval_metrics.py). Warning only.

Not caught: a correct quote misread into a wrong answer (e.g. a wrong subtraction), or
an ambiguous question. See docs/DECISIONS.md, D35.

Needs data/parsed/ (not in git), so it runs locally, not in CI.

Usage:
    uv run python -m eval.check_evidence
"""

import re
import sys
from collections.abc import Iterable

from eval.dataset import EvalItem, QuestionType


def normalize(text: str) -> str:
    """Collapse whitespace and lowercase ("İ" first: Python's lower() adds a combining dot)."""
    return re.sub(r"\s+", " ", text.replace("İ", "i")).strip().lower()


def missing_quotes(item: EvalItem, page_text: dict[tuple[str, int], str]) -> list[str]:
    """Evidence quotes not found on their cited page."""
    return [
        e.quote
        for e in item.evidence
        if normalize(e.quote) not in normalize(page_text.get((e.paper, e.page), ""))
    ]


def present_terms(item: EvalItem, doc_text: dict[str, str]) -> list[str]:
    """Absent terms that do appear in the document: the question is answerable after all."""
    return [
        f"{paper}: {term}"
        for paper, terms in item.absent_terms.items()
        for term in terms
        if normalize(term) in normalize(doc_text.get(paper, ""))
    ]


def build_texts(elements: Iterable) -> tuple[dict[tuple[str, int], str], dict[str, str]]:
    """(paper, page) -> text of that page, and paper -> whole document text."""
    pages: dict[tuple[str, int], list[str]] = {}
    docs: dict[str, list[str]] = {}
    for e in elements:
        for page in e.pages:
            pages.setdefault((e.paper, page), []).append(e.text)
        docs.setdefault(e.paper, []).append(e.text)
    return (
        {key: "\n".join(texts) for key, texts in pages.items()},
        {key: "\n".join(texts) for key, texts in docs.items()},
    )


def main() -> None:
    from eval.dataset import load_dataset
    from eval.run import DATASET
    from ingest.chunk import load_chunks
    from ingest.elements import PARSED_DIR, load_elements

    items = load_dataset(DATASET)
    elements = [e for path in sorted(PARSED_DIR.glob("*.jsonl")) for e in load_elements(path)]
    page_text, doc_text = build_texts(elements)
    chunk_texts: dict[str, list[str]] = {}
    for c in load_chunks():
        chunk_texts.setdefault(c.paper, []).append(normalize(c.text))

    human = [i for i in items if i.verified]
    machine = [i for i in items if not i.verified]
    # Human-verified questions may carry evidence too (added later for evidence recall
    # and the oracle-context eval); their quotes are checked the same way.
    checked = [i for i in items if not i.verified or i.evidence or i.absent_terms]
    failures, split_quotes = 0, 0
    failed_ids: set[str] = set()
    for item in checked:
        if item.type == QuestionType.UNANSWERABLE:
            problems = [f"found in document: {t}" for t in present_terms(item, doc_text)]
        else:
            problems = [f"quote not on its page: {q[:70]}" for q in missing_quotes(item, page_text)]
        failures += bool(problems)
        if problems:
            failed_ids.add(item.id)
        split = [
            e.quote[:60]
            for e in item.evidence
            if not any(normalize(e.quote) in t for t in chunk_texts.get(e.paper, []))
        ]
        split_quotes += len(split)
        status = "FAIL" if problems else "ok  "
        print(
            f"{status} {item.id}"
            + "".join(f"\n       {p}" for p in problems)
            + "".join(f"\n       warning, split across chunks: {q}" for q in split)
        )

    failed_machine = sum(1 for i in machine if i.id in failed_ids)
    print(f"\n{len(items)} questions: {len(human)} verified by a human, "
          f"{len(machine) - failed_machine} by evidence, {failed_machine} failed")  # fmt: skip
    human_checked = [i for i in human if i.evidence or i.absent_terms]
    print(f"human-verified questions with evidence checked: {len(human_checked)}, "
          f"failed: {len(failed_ids) - failed_machine}")  # fmt: skip
    print(f"quotes split across chunks (evidence recall cannot find them): {split_quotes}")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
