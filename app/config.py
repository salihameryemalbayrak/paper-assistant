"""Central configuration, read from environment variables and an optional .env file.

No model name, URL or secret is hard-coded anywhere else in the codebase:
every component reads its settings from here.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # LLM server: any OpenAI-compatible API (Ollama, vLLM, a commercial provider).
    llm_base_url: str
    llm_model: str
    # Local servers ignore the key, but the OpenAI client requires a non-empty value.
    llm_api_key: SecretStr = SecretStr("not-needed")
    llm_temperature: float = 0.0
    # Model for the TR -> EN query translation; empty = LLM_MODEL. A fixed translation model
    # keeps retrieval identical when only the answering model is compared (Phase 9, D48).
    translate_model: str = ""
    llm_timeout_s: float = 120.0

    # Vector database (Qdrant server, see infra/docker-compose.yml).
    qdrant_url: str = "http://localhost:6333"
    # Hugging Face model id for sentence-transformers. Changing it needs a re-index:
    # each model gets its own Qdrant collection (vector sizes differ between models).
    embedding_model: str = "intfloat/multilingual-e5-small"
    # Retriever used by the answer chain; variants in app/retrieval.py, chosen by
    # measurement (docs/DECISIONS.md, D32). Translated variants call the LLM once per question.
    retriever: str = "hybrid_en"
    # Cross-encoder reranker (app/rerank.py, RERANKERS); empty = none. It reranks
    # `rerank_candidates` chunks from the retriever down to the context size.
    reranker: str = ""
    rerank_candidates: int = 20
    # Results per branch before fusion (app/retrieval.py); the fused list is cut to k.
    retrieval_depth: int = 20
    # RRF weight of the BM25 branch; dense branches weigh 1 (app/retrieval.py, D54).
    bm25_weight: float = Field(1.0, gt=0)
    # Chunks given to the answering LLM (the k above). More chunks: more evidence reaches
    # the model, but a longer, noisier prompt (D52).
    context_k: int = Field(5, ge=1, le=20)
    # Answer prompt version (app/ask.py, PROMPTS); compared in the answer eval (D53).
    prompt_version: Literal["v1", "v2"] = "v1"
    # graph: app.graph, a refusal gets one more try with more chunks (D56, measured
    # 32/41 vs 29/41); chain: app.ask, one answer from context_k chunks.
    answer_flow: Literal["graph", "chain"] = "graph"

    # Judge LLM for the full eval (eval/full.py, RAGAS). Any OpenAI-compatible server;
    # kept fixed across runs and written into every result (CLAUDE.md). Empty base URL:
    # the same server as the answering LLM.
    judge_model: str = ""
    judge_base_url: str = ""

    # Tracing (app/tracing.py, Langfuse). Empty keys: no tracing, nothing is sent.
    # Local server: infra/docker-compose.obs.yml; keys written by infra/make_secrets.py.
    langfuse_public_key: str = ""
    langfuse_secret_key: SecretStr = SecretStr("")
    langfuse_base_url: str = ""


@lru_cache
def get_settings() -> Settings:
    """Return the settings, loaded once and cached for the lifetime of the process."""
    return Settings()  # type: ignore[call-arg]  # required fields come from the environment
