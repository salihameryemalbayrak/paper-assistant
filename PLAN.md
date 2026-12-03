# PLAN — Kaynaklı Makale Asistanı (RAG)

Bu dosya projenin aşama aşama yol haritası ve güncel durumu. Kurallar ve teknoloji seçimleri için: `CLAUDE.md`. Kararların gerekçesi ve ölçümleri: `docs/DECISIONS.tr.md` (D1, D2, …).

Her aşamada şu başlıklar var:
- **Hedef:** Bu aşama neden var?
- **Yapılan:** Somut olarak kurulan şey.
- **Komut:** Aşamanın çalıştırılabilir çıktısı (kesin hali CLAUDE.md'deki komut tablosunda).
- **Kararlar:** İlgili DECISIONS kayıtları.
- **Yoklama:** Aşamayı anladığını kontrol eden sorular.

---

## Durum

**Aşama 0–9 tamam; LangGraph cevap akışı (G1) ve MCP sunucusu (G3) tamam.**

**Ölçülmüş ana sonuçlar** (varsayılan: `hybrid_en`, graf akışı; 18 makale, 1.676 chunk, 49 soru; qwen3:4b-instruct, hakem gemma3:12b; Apple M4):

| Ölçüt | Değer |
|---|---|
| Sayfa Recall@5 / MRR | 0,829 / 0,543 (D57) |
| Evidence recall@5 | 0,642 (41 soru; tablo 0,75, şekil 0,50, karşılaştırma 0,42; D57) |
| Doğru cevap (answer accuracy ≥ 0,5) | Zincir 29/41 → graf 32/41 (D56); yeni chunk'larla hakeme göre 33/41, elle okumaya göre 32/41 (D57). 14B, zincirle 33/41 (D48) |
| Doğru ret ("dokümanda yok") | 8/8 |
| Uydurma kaynak etiketi | 0 (graf) |
| Küçük harfli sorular, truecasing ile | evidence recall 0,493 → 0,707 (25 soru, D47) |

**Ölçülüp vazgeçilenler:** her soruya 8 chunk (D52), reranker (D33, D52), prompt v2 (D53), RRF'de BM25 ağırlığı (D54), karşılaştırmalarda makale başına arama (D55).

**Bilinen sınırlamalar:**
- **4B modelin tablo okuması ve ifade eşleştirmesi:** Kanıt bağlamdayken bile yanlış satır/sütun okuyor (q08, q32) ya da makaleden farklı adlandırılan şeyi tanımayıp reddediyor (q25, q45: "en küçük model" = `mE5small`). Prompt'la düzelmedi; 14B çözüyor (D48, D53, D57).
- **Arama hâlâ kaçırıyor:** q09 (Tablo 13'ün parçaları aranan Tablo 2'nin önünde), q13 (şekil chunk'ını dense bulmuyor), q15 (Ragas'ın faithfulness tanımı). Kardeş makaleler dikkat dağıtıyor (q05: mE5 ↔ E5, D34).
- **Sayfa düzeyindeki Recall iyimser:** Doğru sayfanın yanlış chunk'ı da isabet sayılıyor (D28); karar için evidence recall kullanılıyor (D36, D51).
- **Çeviri hataları:** q11 "deneme" → "trial"; q42'de çeviri modeli soruyu çevirmek yerine cevap uydurdu (D32, D35).
- **Hakem sayılarda cömert:** Yanlış sayılı cevaplara 0,5 verebiliyor (q32, q08; D53, D57); sonucu değiştiren cevaplar elle okunuyor.
- **Faithfulness güncel varsayılan için ölçülmedi:** Yalnızca 11-26'daki `dense_tr_bm25_en` koşusunda ve oracle koşusunda var; tam RAGAS ölçümü yapılıyor (D58).
- **Model bazen kısmi cevabın sonuna "Dokümanda bulamadım." ekliyor** (`partial` olarak ayrılıyor) ve kaynak etiketini bozabiliyor (`bge_m-3`; `check_citations` yakalıyor).
- **Qwen Türkçe cevaba Çince kelime karıştırabiliyor** ("检索", D38); 14B'de bir cevap tamamen Çinceye kaydı (D48).
- **Büyük şekil chunk'ları bölünürken altyazı tekrarlanmıyor.**
- **RAGAS bağımlılığı `openai`'yi sabitliyor** (instructor `jiter<0.15`; D39).
- **Sonuç dosyası adında chunk sürümü yok:** Aynı gün aynı seçeneklerle alınan sonuçlar yalnızca `_2` ekiyle ayrılıyor; chunk sayısı dosyanın `corpus` alanında (D57).

**Sıradaki adaylar** (mevcut sistemdeki bilinen sınırlamalar):
1. Faithfulness ölçümünü tamamlamak ve README'ye yazmak (D58).
2. Sonuç dosyası adına chunk sürümünü eklemek.
3. q09: tablo parçalarında altyazıdaki ayırt edici bilgiyi (Recall@100 / Recall@20) korumak; ölçülerek.
4. Bölünen şekil chunk'larında altyazıyı tekrarlamak; ölçülerek.

**Ortamı doğrulama:**
1. Docker Desktop → `docker compose -f infra/docker-compose.yml up -d qdrant`; `ollama serve`. Cevap modeli `qwen3:4b-instruct`, hakem `gemma3:12b` (yalnızca tam eval'de).
2. `uv run pytest` (170 test; RAGAS kurulu değilse 4'ü atlanır).
3. `uv run python -m eval.run --fast`: Recall@5 0,829, MRR 0,543, evidence recall@5 0,642 çıkmalı (D57).

---

## Genel akış

```
             ┌──────────────── ingest (bir kez) ────────────────┐
PDF'ler ──► Docling ──► chunk (sayfa/bölüm/tür metadata) ──► Qdrant (e5-small) + BM25

             ┌──────────────── sorgu (her soru) ────────────────┐
Türkçe soru ──► truecasing ──► TR→EN çeviri ──► dense(TR) + dense(EN) + BM25(EN) ──► RRF
            ──► ilk 5 chunk ──► LLM (kaynaklı prompt) ──► ret mi? ── evet ──► ilk 10 chunk ile bir kez daha
                                                              └── hayır ─► Türkçe cevap + [kaynak, s., §]
                                         │
                                 Langfuse izi + eval
```

---

## Aşama 0 — İskelet

**Hedef:** Her şeyin üstüne kurulacağı temel. Model sunucusu kuralı (`LLM_BASE_URL`) ilk günden çalışsın.

**Yapılan:**
- Klasör yapısı, `pyproject.toml` (`uv`, `ruff`, `pytest`), `.gitignore`, `.env.example`.
- `app/config.py` (`pydantic-settings`), `app/llm.py` (`ChatOpenAI` + `base_url`).
- Türkçe metin normalizasyonu (`app/text.py`) ve testleri.
- GitHub Actions: `ruff` + `pytest`.

**Komut:** `uv sync`, `uv run pytest`, `uv run python -m app.llm "Merhaba"`

**Kararlar:** D1 (LangChain), D2 (OpenAI uyumlu API), D3 (`uv`), D4 (Python 3.12), D5 (ayarlar), D6 (NFC).

**Yoklama:**
- `LLM_BASE_URL`'i değiştirince hangi dosyalar etkilenir?
- `ChatOpenAI` sınıfı neden Ollama ile de çalışıyor?

---

## Aşama 1 — Veri

**Hedef:** Lisansı temiz bir derlem.

**Yapılan:**
- 5 makaleyle başlandı, 18'e çıkarıldı (D34); hepsi CC BY 4.0.
- `data/SOURCES.md`: başlık, arXiv id, lisans, yazarlar, yapılan değişiklikler.
- `ingest/download.py`: lisansı indirmeden önce arXiv'den yeniden kontrol eder, izinli değilse reddeder; sürüm sabitli (`v2` gibi).

**Komut:** `uv run python -m ingest.download`

**Kararlar:** D8 (konu), D9 (lisans), D10 (sürüm), D11 (`urllib`), D34 (5 → 18 makale).

**Yoklama:** arXiv'deki her makaleyi neden kullanamayız?

---

## Aşama 2 — Eval seti (eval-first)

**Hedef:** Sistemi kurmadan önce "iyi"nin ne demek olduğunu tanımlamak.

**Yapılan:**
- `eval/dataset.jsonl`: 49 soru. Tür (tek sayfa, tablo, şekil, karşılaştırma, "dokümanda yok"), ifade biçimi (`term` / `paraphrase` / `inference`), beklenen cevap, kaynak sayfalar.
- İlk 20 soru elle doğrulandı; diğerleri kanıt alıntılarıyla (`evidence`, `absent_terms`) otomatik doğrulanıyor (D35, D51).
- `eval/retrieval_metrics.py`: Recall@k, MRR ve evidence recall, elle yazıldı ve testli.

**Komut:** `uv run python -m eval.check_evidence`, `uv run python -m eval.check_phrasing`

**Kararlar:** D12 (eval-first), D13 (doğru sonucun tanımı), D14 (metrikler), D15 (soru türleri), D35 (kanıtla doğrulama).

**Yoklama:**
- Recall@5 = 0,8, MRR = 0,4 ne anlama gelir?
- "Dokümanda yok" soruları retrieval metriğinde nasıl değerlendirilir?

---

## Aşama 3 — Ingest (PDF → chunk)

**Hedef:** Kaynak gösterebilmenin temeli: her chunk sayfa ve bölüm bilgisini taşır.

**Yapılan:**
- Ayrıştırıcı: Docling, PyMuPDF ile ölçülerek seçildi (D16). OCR kapsam dışı (D49).
- `ingest/parse.py` (bir kez, yavaş) ve `ingest/chunk.py` (hızlı, tekrarlanabilir) ayrı adımlar (D17).
- Chunking: bölüm ve sayfa sınırını aşmaz; boyut embedding modelinin tokenizer'ıyla sayılır (D20, D24). Tablolar bütün ya da başlık satırıyla satır gruplarına bölünür, parçalar yalnızca altyazı başlığını tekrarlar (D57). Şekil altyazıları ayrı chunk.

**Komut:** `uv run python -m ingest.parse`, `uv run python -m ingest.chunk`

**Kararlar:** D16–D21, D24, D49, D57.

**Yoklama:**
- Chunk çok büyük olursa ne olur? Çok küçük olursa?
- Token sınırı neden modele özgüdür?

---

## Aşama 4 — Dense arama + uçtan uca basit RAG

**Hedef:** İlk çalışan sürüm ve baseline ölçümü.

**Yapılan:**
- Qdrant (Docker), multilingual-e5-small (bge-m3 ile ölçülerek seçildi, D25).
- Kaynaklı cevap prompt'u ve LangChain zinciri (`app/ask.py`); cevaptaki etiketler bağlamla karşılaştırılıyor.
- LLM: qwen3:4b-instruct (D27).

**Komut:** `uv run python -m ingest.index`, `uv run python -m app.ask "soru"`, `uv run python -m eval.run --fast`

**Kararlar:** D22, D23, D25–D28.

**Yoklama:**
- Dense arama neden "eşanlamlı" kelimeleri bulabiliyor?
- Prompt'ta "kaynakta yoksa bulamadım de" kuralı neden önemli?

---

## Aşama 5 — Hibrit arama + sorgu çevirisi

**Hedef:** Her eklemenin katkısını ölçerek aramayı güçlendirmek.

**Yapılan:**
- BM25 (`app/bm25.py`) ve RRF birleştirme (`app/retrieval.py`, `EnsembleRetriever`).
- TR→EN sorgu çevirisi (`app/translate.py`), kayıtlı ve elle kontrol edilmiş eval çevirileri.
- Varsayılan `hybrid_en`: dense TR + dense EN + BM25 EN (D46; 20 soruda verilen karar 49 soruda tersine döndü).
- Truecasing: küçük harfle yazılan adlar düzeltiliyor (D47).

**Komut:** `uv run python -m eval.run --fast --retriever <varyant>`

**Kararlar:** D29–D32, D46, D47, D54.

**Yoklama:**
- BM25 hangi tür sorularda dense aramadan iyidir?
- RRF'deki `k` sabiti büyürse ne olur?

---

## Aşama 6 — Reranker

**Hedef:** Cross-encoder ile yeniden sıralamanın katkısını ölçmek.

**Yapılan:**
- `app/rerank.py`: bge-reranker-v2-m3 ve ms-marco-MiniLM. Tablo dolgusunun yol açtığı sessiz kesme bulunup düzeltildi.
- Sonuç: ilk 5'in içindeki sırayı iyileştiriyor, ilk 5'e yeni kanıt getirmiyor, cevapları artırmıyor; varsayılan kapalı.

**Komut:** `uv run python -m eval.run --fast --reranker <bge_m3|minilm_en>`

**Kararlar:** D33, D52.

**Yoklama:**
- Reranker neden doğrudan tüm koleksiyonda kullanılmıyor?
- Reranker recall@1'i artırıp recall@5'i değiştirmiyorsa ne olmuştur?

---

## Aşama 7 — Tam eval + Langfuse

**Hedef:** Cevap kalitesini ölçmek ve her isteği izlenebilir yapmak.

**Yapılan:**
- Cevap eval'i: doğru ret, uydurma etiket, gecikme (`eval/run.py --answers`).
- RAGAS + yerel hakem gemma3:12b: answer accuracy (ana ölçüt), faithfulness, answer relevancy (D39, D40).
- Oracle deneyi: hataların aramadan mı modelden mi geldiği (D51).
- Bağlam boyutu ve prompt denemeleri (D52, D53).
- Langfuse self-host (`obs` profili), LangChain callback'i (D41).
- CI'da hızlı eval ve kalite eşiği; chunk dosyası GitHub Release'te (D42).

**Komut:** `uv run python -m eval.run --answers`, `uv run --group eval python -m eval.full docs/benchmarks/answers/<dosya>.json`

**Kararlar:** D36–D42, D51–D53.

**Yoklama:**
- Faithfulness yüksek ama doğruluk düşükse ne olmuştur?
- Hakem model değişirse eski sonuçlarla neden karşılaştıramayız?

---

## Aşama 8 — API + arayüz + Docker Compose

**Hedef:** Tek komutla ayağa kalkan, gösterilebilir bir sistem.

**Yapılan:**
- FastAPI: `/ask`, `/health` (D43). Streamlit: API'nin ince istemcisi (D44).
- Docker: tek Dockerfile, iki hedef (API, arayüz); Mac'te LLM bilgisayarda. `dev` ve `gpu` profilleri yazıldı ama test edilmedi (D45).
- README: mimari diyagram, sonuç tabloları, ekran görüntüsü, kurulum; temiz bir kopyada Quickstart adımlarıyla denendi.

**Komut:** `uv run uvicorn app.api:app --port 8000`, `uv run --group ui streamlit run ui/app.py`, `docker compose -f infra/docker-compose.yml up -d --build`

**Kararlar:** D43–D45.

**Yoklama:** Mac'ten bir GPU makinesine geçerken neyi değiştiririz, neyi değiştirmeyiz?

---

## Aşama 9 — Model karşılaştırması

**Hedef:** "Küçük model + iyi arama yeterli mi?" sorusunu sayılarla cevaplamak.

**Yapılan:**
- qwen3:4b-instruct ve qwen2.5:14b aynı arama ve bağlamla (kayıtlı çeviriler, D48): 29 → 33/41, tablolarda 3 → 8/10; 14B ~3 kat yavaş, 9 GB bellek.
- LLM hız ölçümü (`eval/llm_speed.py`), takas etkinliğiyle birlikte.

**Komut:** `LLM_MODEL=<model> uv run python -m eval.run --answers --stored-translations`

**Kararlar:** D48.

**Yoklama:** Küçük model hangi soru türünde en çok geride kaldı, neden?

---

## Genişletilmiş sürüm

### G1 — LangGraph cevap akışı (D55–D56)
- Önce ölçüldü: karşılaştırma soruları için makale başına arama, kusursuz router'la bile üst sınırı baseline'ın altında kaldığı için yapılmadı (D55).
- `app/graph.py`: arama (ilk 10 chunk) → cevap (ilk 5 ile) → deterministik kontrol → tam ret ise 10 chunk'la bir kez daha cevap. 29 → 32/41, kayıp yok, doğru ret 8/8. Varsayılan akış (`ANSWER_FLOW=graph`).

### G3 — MCP sunucusu (D50)
- `app/mcp_server.py`: `search` aracı ve `papers://list` kaynağı (stdio). MCP Inspector, testler ve Claude Desktop ile doğrulandı.

---

## İlerleme kontrol listesi

- [x] Aşama 0 — İskelet
- [x] Aşama 1 — Veri
- [x] Aşama 2 — Eval seti
- [x] Aşama 3 — Ingest
- [x] Aşama 4 — Dense + basit RAG
- [x] Aşama 5 — Hibrit arama + sorgu çevirisi
- [x] Aşama 6 — Reranker (varsayılan kapalı)
- [x] Aşama 7 — Tam eval + Langfuse
- [x] Aşama 8 — API + arayüz + Docker Compose
- [x] Aşama 9 — Model karşılaştırması (4B ↔ 14B)
- [x] G1 — LangGraph cevap akışı
- [x] G3 — MCP sunucusu

## Açık sorular

- Küçük yerel model: `qwen3:4b-instruct` (D27). Başka küçük modeller ölçülmedi; Çince karışma sorunu (D38) bir gerekçe olabilir.
- Şekil altyazıları yeterli mi? Şekil evidence recall@5 0,50; şekil cevapları graf ile 6/8.
- `inference` sorularında model zayıf (D53); `paraphrase` sorularında arama iyi (R@5 0,964).
