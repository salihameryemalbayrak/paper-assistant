# PLAN — Çok Modlu Makale Asistanı (agentic RAG)

Bu dosya projenin aşama aşama yol haritası. Kurallar ve teknoloji seçimleri için: `CLAUDE.md`.
Takvim yok; her aşama, "bitti" kriteri sağlanınca tamamlanmış sayılır.

**Her aşamada şu başlıklar var:**
- **Hedef:** Bu aşama neden var?
- **Yapılacaklar:** Somut işler.
- **Çıktı / komut:** Aşama sonunda çalıştırılabilen şey. Komutlar plan aşamasında taslaktır; kesin hali README ve CLAUDE.md'deki komut tablosuna yazılır.
- **Bitti kriteri:** Ölçülebilir koşul.
- **DECISIONS.md:** Bu aşamada `docs/DECISIONS.md`'ye yazılacak "neden bu seçim" notları.
- **Yoklama:** Aşama sonunda sorulacak 2–3 soru.

---

## Durum

**Temel sürüm (Aşama 0–8) tamam; genişletilmiş sürümden G1 (LangGraph) ve G3 (MCP) tamam.** Aşama 9'da 4B ↔ 14B karşılaştırması yapıldı; vLLM benchmark'ı ve ticari API ölçülmedi (D48).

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
- **Qwen Türkçe cevaba Çince kelime karıştırabiliyor** ("检索", D38); 14B'de bir cevap tamamen Çinceye kaydı (D48). Seçenek: Çin kaynaklı olmayan bir cevap modeli (`LLM_MODEL` ile; Gemma seçilirse hakem değişmeli, D39).
- **Büyük şekil chunk'ları bölünürken altyazı tekrarlanmıyor.**
- **RAGAS bağımlılığı `openai`'yi sabitliyor** (instructor `jiter<0.15`; D39).
- **Sonuç dosyası adında chunk sürümü yok:** Aynı gün aynı seçeneklerle alınan sonuçlar yalnızca `_2` ekiyle ayrılıyor; chunk sayısı dosyanın `corpus` alanında (D57).

**Sıradaki adaylar:**
1. G2 — Guardrails (çıktı doğrulama: Çince karakter, kaynaksız cevap; prompt injection test seti).
2. vLLM benchmark'ı (Colab; ertelendi, kök neden Aşama 9 notunda) ve prefill süresinin ölçümü.
3. G4 — LoRA (Colab).
4. Ticari API karşılaştırması: yalnızca istenirse (ücretli, bkz. CLAUDE.md Maliyet kuralı).

**Ortamı doğrulama:**
1. Docker Desktop → `docker compose -f infra/docker-compose.yml up -d qdrant`; `ollama serve`. Cevap modeli `qwen3:4b-instruct`, hakem `gemma3:12b` (yalnızca tam eval'de).
2. `uv run pytest` (170 test; RAGAS kurulu değilse 4'ü atlanır).
3. `uv run python -m eval.run --fast`: Recall@5 0,829, MRR 0,543, evidence recall@5 0,642 çıkmalı (D57).

**Aşama 9 notu — vLLM (Colab, T4) kök nedeni, tekrar denenirse:** vLLM 0.31–0.34 CUDA'da warm-up'ta koşulsuz `cutlass` import ediyor. Modül kurulu (`nvidia-cutlass-dsl`), ama yolu bir `.pth` dosyasıyla yalnızca Python açılırken ekleniyor; notebook çekirdeği kurulumdan önce açık olduğu için görmüyor. Çözüm: kurulumdan sonra oturumu yeniden başlatmak ya da `nvidia_cutlass_dsl/dsl_packages`'ı `sys.path`'e eklemek. T4'te FA2 yok, `attention_backend="TRITON_ATTN"` gerekiyor.

---
## Genel akış (hedef mimari)

```
             ┌───────────── ingest (bir kez) ─────────────┐
PDF'ler ──► ayrıştır ──────► chunk (sayfa/bölüm/tür metadata) ──► Qdrant + BM25 indeksi

             ┌───────────── sorgu (her soru) ─────────────┐
Türkçe soru ──► TR→EN çeviri ──► BM25(EN) + Dense(TR, EN) ──► RRF ──► reranker
            ──► top-k chunk ──► LLM (kaynaklı prompt) ──► Türkçe cevap + [kaynak, s., §]
                                         │
                                 Langfuse izi + eval
```

---

## Aşama 0 — İskelet

**Hedef:** Her şeyin üstüne kurulacağı temel. Model sunucusu kuralı (`LLM_BASE_URL`) ilk günden çalışsın.

**Yapılacaklar:**
- Repo klasör yapısı (`app/`, `ingest/`, `eval/`, `ui/`, `infra/`, `docs/`, `data/`, `tests/`, `notebooks/`).
- `pyproject.toml`: `uv` ile bağımlılıklar, `ruff` ve `pytest` ayarları.
- `.gitignore` (PDF'ler, indeks verisi, `.env`, model dosyaları), `.env.example`.
- `app/config.py`: `pydantic-settings` ile tüm ayarlar tek yerde (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, …).
- `app/llm.py`: LangChain `ChatOpenAI` ile ayarlardan beslenen LLM istemcisi.
- Ollama kurulumu, küçük bir model (3–4B) ile "merhaba" çağrısı.
- Türkçe karakter/Unicode normalizasyonu için ilk yardımcı fonksiyon + testi.
- GitHub Actions: `ruff check` + `pytest`.
- İngilizce README iskeleti (amaç, mimari taslağı, kurulum).
- `docs/DECISIONS.md` dosyasını oluştur.

**Çıktı / komut:** `uv sync`, `uv run pytest`, `uv run python -m app.llm "Merhaba"`

**Bitti kriteri:**
- Testler ve lint yerelde ve CI'da yeşil.
- Model yalnızca `.env` değiştirilerek değiştirilebiliyor.

**DECISIONS.md:**
- LangChain nedir, neden LangChain (neden LlamaIndex değil)?
- Neden OpenAI uyumlu API soyutlaması?
- Neden `uv`?

**Yoklama:**
- `LLM_BASE_URL`'i değiştirince hangi dosyalar etkilenir?
- `ChatOpenAI` sınıfı neden Ollama ile de çalışıyor?

---

## Aşama 1 — Veri

**Hedef:** Az ama lisansı temiz veriyle başlamak.

**Yapılacaklar:**
- CC-BY / CC0 lisanslı 5 makale seç (farklı yapılarda olsun: tablo ağırlıklı, şekil ağırlıklı, en az bir taranmış sayfalı PDF).
- Her birini `data/SOURCES.md`'ye kaydet (başlık, URL, lisans, kısa ad).
- `ingest/download.py`: `SOURCES.md`'den okuyup PDF'leri `data/raw/` altına indirir (git dışında).

**Çıktı / komut:** `uv run python -m ingest.download`

**Bitti kriteri:**
- 5 PDF indirildi.
- Lisanslar kayıtlı.
- `git status` PDF göstermiyor.

**DECISIONS.md:** Neden açık lisans? "Açık erişim" ile "açık lisans" arasındaki fark.

**Yoklama:** arXiv'deki her makaleyi neden kullanamayız?

---

## Aşama 2 — Eval seti (eval-first)

**Hedef:** Sistemi kurmadan önce "iyi"nin ne demek olduğunu tanımlamak.

**Yapılacaklar:**
- 20 soruluk ilk set, `eval/dataset.jsonl` dosyasında. Her satırda:
  - soru (TR)
  - beklenen cevap
  - kaynak makale, sayfa ve bölüm
  - soru türü
- Soru türleri: tek sayfa, tablo, şekil, iki makale karşılaştırma, "dokümanda yok".
- `eval/retrieval_metrics.py`: Recall@k ve MRR (kendi yazdığın betik; kütüphane yok).
- Sahte bir retrieval çıktısıyla metrik betiğinin testleri.

**Çıktı / komut:** `uv run python -m eval.retrieval_metrics --help`, `uv run pytest tests/test_metrics.py`

**Bitti kriteri:**
- 20 soru elle doğrulandı.
- Metrik betiği testli ve doğru hesaplıyor.

**DECISIONS.md:**
- Recall@k ve MRR nedir, ne farkı var?
- Neden eval-first?

**Yoklama:**
- Recall@5 = 0.8, MRR = 0.4 ne anlama gelir?
- "Dokümanda yok" soruları retrieval metriğinde nasıl değerlendirilir?

---

## Aşama 3 — Ingest (PDF → chunk)

**Hedef:** Kaynak gösterebilmenin temeli. Her chunk sayfa ve bölüm bilgisini taşımalı.

**Yapılacaklar:**
- **Ayrıştırıcı karşılaştırması:** Docling ve PyMuPDF'i 3–5 makalede dene. Kıyas noktaları: bölüm başlığı doğruluğu, tablo kalitesi, OCR, süre, disk kullanımı. Birini seç.
- Taranmış sayfalarda OCR.
- Tablo → Markdown chunk.
- Şekil → caption chunk (opsiyonel küçük VLM açıklaması sonraya bırakılabilir).
- **Chunking:** Bölüm sınırlarına saygılı, token sınırlı. LangChain text splitter kullanılır, chunk boyutu ve örtüşme ayarlanır.
- Her chunk bir LangChain `Document` olur. Metadata: `paper`, `page`, `section`, `type` (text/table/figure), `chunk_id`.
- Türkçe/Unicode testleri.

**Çıktı / komut:** `uv run python -m ingest.build --input data/raw --out data/chunks.jsonl`

**Bitti kriteri:**
- Tüm makaleler chunk'landı.
- Rastgele 10 chunk elle kontrol edildi: sayfa ve bölüm doğru.
- Tablo ve şekil chunk'ları mevcut.

**DECISIONS.md:**
- Docling mi PyMuPDF mi (ölçümlerle)?
- Chunk boyutu ve örtüşme neden bu değerler?
- Neden bölüm farkında chunking?

**Yoklama:**
- Chunk çok büyük olursa ne olur? Çok küçük olursa?
- Örtüşme (overlap) neden var?

---

## Aşama 4 — Dense arama + uçtan uca basit RAG

**Hedef:** İlk çalışan sürüm ve **baseline** ölçümü.

**Yapılacaklar:**
- Qdrant'ı Docker ile çalıştır.
- LangChain Qdrant entegrasyonu ile indeksleme.
- **Embedding karşılaştırması:** bge-m3 ile multilingual-e5-small (Hugging Face `sentence-transformers`). Hızlı eval ile ölçülür.
- Kaynaklı cevap prompt şablonu:
  - Yalnızca verilen chunk'lardan cevap ver.
  - `[kısa_ad, s.X, §Y]` formatında kaynak göster.
  - Kaynakta yoksa "Dokümanda bulamadım." de.
- LangChain zinciri: retriever → prompt → LLM → çıktı.
- CLI: `uv run python -m app.ask "soru"`.

**Çıktı / komut:** `uv run python -m ingest.index`, `uv run python -m app.ask "..."`, `uv run python -m eval.run --fast`

**Bitti kriteri:**
- 20 soruya cevap üretiliyor.
- Baseline Recall@k/MRR `docs/benchmarks/` altına kaydedildi (model, donanım ve tarih bilgisiyle).

**DECISIONS.md:**
- Retriever nedir, zincir (chain) nedir?
- Embedding modeli seçimi (ölçümle).
- Prompt tasarımı.

**Yoklama:**
- Dense arama neden "eşanlamlı" kelimeleri bulabiliyor?
- Prompt'ta "kaynakta yoksa bulamadım de" kuralı neden önemli?

---

## Aşama 5 — Hibrit arama + sorgu çevirisi

**Hedef:** Projenin yıldızı. Her eklemenin katkısını ölçmek.

**Yapılacaklar:**
- [x] **5a** BM25 retriever: kendi `BaseRetriever` sınıfımız (`app/bm25.py`, rank-bm25, teknik terimleri koruyan kelime ayırıcı, stopword'ler). D29, D30.
- [x] **5b** RRF ile birleştirme: LangChain `EnsembleRetriever` (`app/retrieval.py`, `RETRIEVER=dense|bm25|hybrid`). RRF formülü testlerde elle örnekle doğrulandı. D31.
- [x] **5c** TR→EN sorgu çevirisi (`app/translate.py`), eval için kayıtlı ve elle kontrol edilmiş çeviriler (`eval/translations.jsonl`), çevirili varyantlar (`BRANCHES` tablosu). Varsayılan: `dense_tr_bm25_en`. D32.
- **Ablation:** Her varyant hızlı eval ile ölçülür ve tabloya yazılır:
  - [x] yalnızca dense (TR): Recall@10 0,750, MRR 0,509
  - [x] yalnızca BM25 (TR): Recall@10 0,750, MRR 0,485 (sıra değişikliği: BM25 Türkçe sorguyla da ölçüldü)
  - [x] hibrit, çevirisiz: Recall@10 0,812, MRR 0,487
  - [x] dense (EN): Recall@10 0,844, MRR 0,492
  - [x] dense (TR+EN): Recall@10 0,812, MRR 0,552
  - [x] BM25 (EN): Recall@10 0,906, MRR 0,646
  - [x] hibrit, çevirili (dense TR + dense EN + BM25 EN): Recall@10 0,844, MRR 0,556
  - [x] **dense (TR) + BM25 (EN)**: Recall@5 0,781 (en iyi), Recall@10 0,844, MRR 0,563 → varsayılan
- [x] Çeviri adımının gecikmesi ölçüldü: ortanca 0,83 sn/soru (qwen3:4b-instruct, Apple M4).

**Çıktı / komut:** `uv run python -m eval.run --fast --retriever <varyant>` (varyantlar: `app/retrieval.py`, `BRANCHES`); cevap eval: `uv run python -m eval.run --answers` (`RETRIEVER=...` ile)

**Bitti kriteri:** Ablation tablosu `docs/benchmarks/` altında. Seçilen varyantın gerekçesi sayılarla yazıldı.

**DECISIONS.md:**
- Neden hibrit arama?
- RRF nasıl çalışır, neden skor normalizasyonu gerekmez?
- Sorgu çevirisi: katkısı ve bedeli.

**Yoklama:**
- BM25 hangi tür sorularda dense aramadan iyidir?
- RRF'deki `k` sabiti büyürse ne olur?

---

## Aşama 6 — Reranker

**Hedef:** İlk aşamada geniş getirilen sonuçları hassas şekilde yeniden sıralamak.

**Yapılacaklar:**
- [x] Cross-encoder reranker: `CrossEncoderReranker` (langchain-classic) + kendi `BaseCrossEncoder` sarmalayıcımız (`app/rerank.py`). İki model karşılaştırıldı: bge-reranker-v2-m3 (TR soru), ms-marco-MiniLM-L6-v2 (EN soru).
- [x] Akış: 20 aday → reranker → ilk 5 (cevap) / ilk 10 (hızlı eval).
- [x] Hızlı eval, cevap eval ve gecikme ölçümü. Tablo dolgusunun yol açtığı sessiz kesme bulunup düzeltildi (94 tablo → 0). D33.
- [ ] Denenmemiş: reranker + 3 chunk'lık bağlam; bge float16.

**Çıktı / komut:** `uv run python -m eval.run --fast --retriever dense_tr_bm25_en --reranker <bge_m3|minilm_en>`; cevap eval: `RERANKER=minilm_en uv run python -m eval.run --answers`

**Bitti kriteri:** Reranker'lı ve reranker'sız karşılaştırma tabloda (doğruluk + gecikme).

**DECISIONS.md:**
- Bi-encoder (embedding) ile cross-encoder (reranker) arasındaki fark.
- Neden iki aşamalı arama?

**Yoklama:**
- Reranker neden doğrudan tüm koleksiyonda kullanılmıyor?
- Aday sayısını artırmak neyi iyileştirir, neyi kötüleştirir?

---

## Aşama 7 — Tam eval + Langfuse

**Hedef:** Cevap kalitesini ölçmek ve her isteği izlenebilir yapmak.

**Yapılacaklar:**
- Eval setini 40–60 soruya genişlet (CLAUDE.md'deki tür dağılımı). Terimsiz, doğal Türkçe sorular da eklenmeli (D30).
- Chunk düzeyinde alaka ölçütü: Sayfa düzeyindeki Recall, reranker'ın getirdiği "ilgili ama cevabı içermeyen" chunk'ları göremiyor (D28, D33).
- Reranker kararı yeniden ölçülür (D33).
- RAGAS: faithfulness ve answer relevancy. Hakem LLM sabitlenir ve adı kaydedilir.
- "Dokümanda yok" sorularında doğru reddetme oranı (kendi metriğin).
- Kaynak formatı doğrulaması: cevaptaki her kaynak getirilen chunk'larda var mı?
- Langfuse: LangChain callback ile iz kaydı. `obs` profili ya da Langfuse Cloud. `LANGFUSE_*` yoksa iz kaydı kapalı.
- CI'a hızlı eval eklenir; eşik altına düşerse CI kırmızı olur.

**Çıktı / komut:** `uv run python -m eval.run --full`

**Bitti kriteri:**
- Tam eval raporu `docs/benchmarks/` altında.
- Bir sorgunun Langfuse izi görülebiliyor.
- CI'da hızlı eval çalışıyor.

**DECISIONS.md:**
- Faithfulness ve relevancy nedir?
- LLM-as-judge yaklaşımının sınırları.
- Neden Langfuse?

**Yoklama:**
- Faithfulness yüksek ama relevancy düşükse ne olmuştur?
- Hakem model değişirse eski sonuçlarla neden karşılaştıramayız?

---

## Aşama 8 — API + arayüz + Docker Compose

**Hedef:** Tek komutla ayağa kalkan, gösterilebilir bir sistem.

**Yapılacaklar:**
- FastAPI: `/ask` (cevap + kaynaklar) ve `/health` uç noktaları.
- Streamlit arayüz: soru kutusu, cevap, tıklanabilir kaynak listesi (makale, sayfa, bölüm).
- `infra/docker-compose.yml` profilleri: `dev` (Ollama), `gpu` (vLLM), `obs` (Langfuse).
- arm64 + amd64 imajları; Docker disk sınırı notu.
- README:
  - mimari diyagram
  - sonuç tabloları
  - ekran görüntüsü / GIF
  - kurulum adımları

**Çıktı / komut:** `docker compose -f infra/docker-compose.yml --profile dev up`

**Bitti kriteri:**
- Temiz bir makinede README adımlarıyla sistem çalışıyor.
- Arayüzden soru sorulup kaynaklı cevap alınıyor.

**DECISIONS.md:**
- Neden Streamlit?
- Compose profilleri neden var?

**Yoklama:**
- Mac'ten GPU makinesine geçerken neyi değiştiriyoruz, neyi değiştirmiyoruz?

---

## Aşama 9 — Model karşılaştırma matrisi

**Hedef:** "Küçük model + iyi arama yeterli mi?" sorusunu sayılarla cevaplamak.

**Yapılacaklar:**
- Aynı hat (aynı retrieval, aynı prompt) üç modelle çalıştırılır:
  - küçük yerel model (3–4B)
  - daha büyük açık model
  - ticari API
- Ölçülenler: doğruluk (RAGAS + reddetme oranı), gecikme (p50/p95), maliyet.
- vLLM benchmark'ı Colab notebook'unda (`notebooks/`). Sonuçlar JSON/CSV olarak kaydedilir.
- Her sonuçla birlikte donanım ve model adı yazılır.

**Çıktı / komut:** `uv run python -m eval.compare --models config/models.yaml`

**Bitti kriteri:** Karşılaştırma tablosu `docs/benchmarks/` ve README'de.

**DECISIONS.md:** Sonuçların yorumu; hangi durumda hangi model?

**Yoklama:** Küçük model hangi soru türünde en çok geride kaldı, neden?

---

## Genişletilmiş sürüm (sırayla, opsiyonel)

### G1 — LangGraph akışı (tamam, D55–D56)
- İlk tasarım (planla → ara → yeterli mi? → yeniden yaz / tablo oku / karşılaştır) ölçüme göre değişti: makale başına arama, kusursuz router'la bile üst sınırı baseline'ın altında kaldığı için yapılmadı (D55).
- Yapılan (`app/graph.py`): arama (ilk 10 chunk) → cevap (ilk 5 ile) → deterministik kontrol → tam ret ise 10 chunk'la bir kez daha cevap. Serbest tool calling yok.
- Eval: zincirle aynı ilk deneme; 29 → 32/41, kayıp yok, doğru ret 8/8 (D56). Varsayılan akış (`ANSWER_FLOW=graph`).
- **DECISIONS.md:** LangGraph nedir (state, düğüm, koşullu kenar)? Neden deterministik graf, neden serbest ajan değil?

### G2 — Guardrails
- Kaynaksız cevabı engelleme.
- Prompt injection test seti (ör. PDF içine gömülü talimatlar).
- Çıktı formatı doğrulama.
- Testler CI'da çalışır.

### G3 — MCP sunucusu
- Arama aracını MCP üzerinden dışa açan küçük bir sunucu.
- Bir MCP istemcisinden test edilir.

### G4 — LoRA fine-tuning
- Hugging Face PEFT ile Colab'da küçük modele LoRA.
- Eval ile önce/sonra karşılaştırması.
- Sonuçlar `docs/benchmarks/` altında.

---

## İlerleme kontrol listesi

- [x] Aşama 0 — İskelet
- [x] Aşama 1 — Veri
- [x] Aşama 2 — Eval seti
- [x] Aşama 3 — Ingest (OCR kapsamdan çıkarıldı, D49)
- [x] Aşama 4 — Dense + basit RAG (baseline: e5-small, qwen3:4b-instruct)
- [x] Aşama 5 — Hibrit arama + sorgu çevirisi (D32; varsayılan D46'dan beri `hybrid_en`)
- [x] Aşama 6 — Reranker (varsayılan kapalı: cevap kazancı ölçülmedi, D33)
- [x] Aşama 7 — Tam eval + Langfuse (49 soru, RAGAS + yerel hakem, Langfuse self-host, CI'da hızlı eval)
- [x] Aşama 8 — API + arayüz + Docker Compose (FastAPI, Streamlit, Docker; README Quickstart testi 2026-11-28: GitHub'dan temiz kopya, 11 adım çalıştı, `chunks.jsonl` byte byte aynı, hızlı eval aynı sayılar)
- [ ] Aşama 9 — Model karşılaştırma matrisi (4B ↔ 14B tamam; vLLM/Colab ve ticari API yok, D48)
- [x] G1 — LangGraph akışı (D56; ret gelince ek bağlam, deterministik)
- [ ] G2 — Guardrails
- [x] G3 — MCP sunucusu (D50; arama aracı + makale listesi, stdio)
- [ ] G4 — LoRA

## Açık sorular

- Küçük yerel model: `qwen3:4b-instruct` (D27). Alternatifler (`gemma3:4b`, `llama3.2:3b`) ölçülmedi; Çince karışma sorunu (D38) bir gerekçe olabilir.
- Şekiller için VLM açıklaması gerekir mi, yoksa altyazı yeterli mi? Şekil evidence recall@5 0,50; şekil cevapları graf ile 6/8.
- Terimsiz, doğal Türkçe sorular: ifade biçimi etiketleri (`term` / `paraphrase` / `inference`) eklendi; `paraphrase` sorularında arama iyi (R@5 0,964), `inference` sorularında model zayıf (D53).
- fastembed BM25 (kök bulmalı) ile bizim BM25'in karşılaştırması: isteğe bağlı deney (D29).
