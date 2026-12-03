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

## Nerede kaldık (son oturum: 2026-12-02)

**2026-12-02 oturumu: genişletilmiş sürüm için sade plan seçildi.**
- **Değerlendirilip çıkarılanlar:** büyük "araştırma ajanı" planı (dış makale arama/indirme, insan onayı, checkpointer, serbest tool calling ile çok araçlı ajan, tablo hesap aracı). Gerekçe: projeye göre fazla karmaşık; bir kısmı ölçülemiyor; 4B modelin araç çağırma güvenilirliği bilinmiyor.
- **Sade plan:**
  1. [x] MCP sunucusu (G3, D50): `app/mcp_server.py`. `search` aracı ve `papers://list` kaynağı. Inspector CLI, testler ve Claude Desktop ile (elle) doğrulandı. Node.js kuruldu (Inspector için).
  2. [x] Küçük LangGraph akışı (G1, D56): `app/graph.py`. Arama (ilk 10 chunk) → cevap (ilk 5 ile) → deterministik kontrol → tam ret ise 10 chunk'la bir kez daha cevap. Serbest tool calling yok. İlk tasarım (router + makale başına arama) ön ölçümde elendi (D55).
  3. [x] Tablo düzeltmesi (D57): bölünen tablolarda yalnızca altyazı başlığı tekrarlanıyor, dolgu sıkıştırıldı. Evidence recall@5 0,593 → 0,642 (tablo 0,65 → 0,75); cevaplarda elle okumaya göre değişiklik yok (4B tablo okuma sınırı). CI eşikleri 0,80 / 0,61.
- **İlk 20 soruya kanıt eklendi (D51):** Evidence recall artık 41 soru üzerinden. Varsayılan retriever 0,707 (25 soru) → 0,593 (41 soru). CI kapısı `--min-evidence5` 0,57.
- **Oracle deneyi (D51):** Kanıt kesin olarak bağlamdayken 4B 29 → 35/41 (tablo 3 → 7/10, şekil 4 → 7/8). 12 yanlışın 7'si arama, 3'ü model, 2'si ikisi. Kalan model hatalarının 4/6'sı gereksiz ret.
  - Sonraki adaylar: (a) tablo/şekil aramasını iyileştirmek, (b) gereksiz reddi azaltan, ölçülen bir prompt değişikliği. G1 bu bulguya göre yeniden değerlendirilecek.
- **Arama tarafı denendi (D52):** Reranker 41 soruyla yeniden ölçüldü, evidence recall@5 değişmedi (kapalı kalıyor). Bağlam 5 → 8: 29 → 30/41, gürültü payında; 2 uydurma etiket, +%15 gecikme. `CONTEXT_K` artık ayar, varsayılan 5.
  - Darboğaz: kanıt bağlamdayken gereksiz ret (8 chunk'la q25, q32, q39, q45). Ret için prompt değişikliği denendi (D53).
- **Prompt v2 denendi (D53):** Hesap/birleştirmeye izin veren, reti daraltan prompt: 29 → 29/41, doğru ret 8/8 korundu, 1 uydurma etiket. Hedeflenen retler (q25, q45) sürüyor; aynı prompt'la 14B bunları cevaplıyor, yani sınır 4B'nin kapasitesi. Varsayılan v1; `PROMPT_VERSION` ayarı eklendi.
  - Kalan hatalar: arama (q08, q09, q11, q13) ve 4B'nin ifade eşleştirme sınırı (inference soruları).
- **RRF'de BM25 ağırlığı denendi (D54):** 1 → 1,5 / 2 / 3: evidence recall@5 0,593 → 0,520 / 0,520 / 0,480. Yalnızca BM25'in bulduğu kanıt, üç kolun ortak adayını yenemiyor. `BM25_WEIGHT` ayarı eklendi, varsayılan 1.
- **G1 ön ölçümü (D55):** Oracle router ile bile makale başına arama karşılaştırmada kötüleştiriyor (evidence recall@5 0,417 → süzme 0,375, alt sorgu 0,292). `route` + makale başına arama yapılmıyor.
- **G1 yapıldı (D56):** `app/graph.py`, LangGraph: ret gelince 10 chunk'la bir kez daha dene (karar deterministik). 29 → 32/41, kayıp yok, doğru ret 8/8, uydurma etiket 0; ret gelen sorularda ~+6 sn. Graf varsayılan yapıldı (`ANSWER_FLOW=graph`; CLI, API, arayüz, eval), README'ye bölüm ve "ölçüp vazgeçtiklerimiz" tablosu eklendi.
- **Disk:** Boş alan 8,5 GB'a düştü (11-28'de ~23 GB). Kaynağı araştırılmadı; yeni model indirmeden önce bakılmalı.

## Önceki oturum (2026-11-28)

**Durum: Temel sürüm tamam.** Aşama 0–8 bitti, Aşama 9 büyük ölçüde bitti. Açık kalan tek madde ertelenen vLLM benchmark'ı. Son commit: `5605b67` (+ PLAN.md'deki Çince-kelime notu; commit/push edilmediyse önce o).

**Son oturumda (2026-11-28) yapılanlar:**
- **README Quickstart testi:** GitHub'dan temiz kopya, 11 adım sırayla çalıştırıldı.
  - İndirilen PDF'ler ve `chunks.jsonl` çalışma kopyasıyla byte byte aynı.
  - Hızlı eval aynı sayıları verdi (R@5 0,780, evidence recall@5 0,707).
  - Sınır: uv ve Hugging Face önbellekleri hazırdı. API, arayüz ve Docker bölümleri bu testte ayrıca denenmedi.
- **OCR kapsamdan çıkarıldı (D49).** Docling'in varsayılan ayarında OCR açık, ama hiç ölçülmedi; "taranmış belge destekleniyor" denmez.
- **vLLM/Colab ertelendi**, notebook kaldırıldı. Kök neden aşağıda, Aşama 9 notunda.
- **CV metni hazırlandı** (sohbette; İngilizce ve Türkçe). Kurallar:
  - "Agentic" yazılmaz (G1 bitmeden yazılmış bir not; G1 artık var, D56). Graf deterministik bir düzeltme döngüsü; CV'de "LangGraph ile ret gelince ek bağlamla yeniden deneyen akış, 29 → 32/41" gibi ölçülmüş haliyle yazılır, "otonom ajan" denmez.
  - vLLM ölçülmüş sonuç gibi yazılmaz.
  - Her sayı README tablosundan alınır.

**Ölçülmüş ana sonuçlar** (hybrid_en, 18 makale, 1734 chunk, 49 soru, qwen3:4b-instruct, hakem gemma3:12b, Apple M4):

| Ölçüt | Değer |
|---|---|
| Sayfa R@5 / MRR | 0,780 / 0,539 (dense TR: 0,561) |
| Evidence recall@5 | 0,593 (41 soru; 25 soruda 0,707; dense TR: 0,362) |
| Doğru cevap (answer accuracy ≥ 0,5) | 29/41; 14B ile 33/41 (D48) |
| Doğru ret | 8/8 |
| Küçük harfli sorular, truecasing ile | 0,493 → 0,707 evidence recall (D47) |

**Önceki aşamaların özeti:** Ayrıntılar aşağıdaki aşama bölümlerinde ve DECISIONS'ta.
- Aşama 7: 18 makale, 49 soru, RAGAS, Langfuse, CI'da hızlı eval (D34–D42).
- Aşama 8: FastAPI, Streamlit, Docker, README; varsayılan `hybrid_en` (D43–D46); truecasing (D47).

**Aşama 9 (büyük ölçüde tamam, D48):**
- [x] Küçük (qwen3:4b) ve büyük (qwen2.5:14b) model, aynı bağlamla.
  - Doğru cevap 29 → 33/41; tablo 3 → 8/10; çıkarım 6 → 11/11. Tek sayfa sorularında 4B daha iyi (15/15).
  - 14B, q02'de Çinceye kayıp anlamsız bir cevap üretti.
- [x] Hız ölçümü (`eval.llm_speed`). Docker kapalıyken; takas sonuçla birlikte kaydediliyor.
- [x] `TRANSLATE_MODEL`, `--stored-translations`, p95 gecikme.
- [ ] Ticari API: kullanıcı kararıyla ölçülmedi (ücretsiz kalınıyor).
- [ ] vLLM benchmark (Colab, T4): **ertelendi** (kullanıcı kararı; Colab'da T4'e bağlanılamadı, notebook kaldırıldı). Bulunan kök neden, tekrar denenirse diye: vLLM 0.31–0.34 CUDA'da warm-up'ta koşulsuz `cutlass` import ediyor. Modül kurulu (`nvidia-cutlass-dsl`), ama yolu bir `.pth` dosyasıyla yalnızca Python açılırken ekleniyor. Notebook çekirdeği kurulumdan önce açık olduğu için görmüyor. Çözüm: kurulumdan sonra oturumu yeniden başlatmak ya da `nvidia_cutlass_dsl/dsl_packages`'ı `sys.path`'e eklemek. T4'te FA2 yok, `attention_backend="TRITON_ATTN"` gerekiyor.
- [ ] Prefill (prompt işleme) süresinin önbelleksiz ölçümü.
- **Bilinen sorun (README testinde görüldü), işlem yapılmadı (kullanıcı kararı):** qwen3:4b-instruct Türkçe cevaba bazen Çince kelime karıştırıyor (Ragas sorusunda "检索" = retrieval; 14B'de q02'ye benzer). Sayaç veya prompt kuralı eklenmeyecek. Seçenek: Çin kaynaklı olmayan bir cevap modeli, kod değişmeden `LLM_MODEL` ile. Not: gemma3:12b hakem olduğu için Gemma cevap modeli olursa hakem değişmeli (self-preference, D39).
- **Sıradaki seçenekler:**
  1. Aşama 9 yoklaması (yapılmadı).
  2. G1 LangGraph: tablo okuma aracı ve belge karşılaştırma. Ölçümlerde en zayıf iki tür bunlar (tablo 3/10, karşılaştırma evidence recall@5 0,533). Biterse CV'ye ölçülmüş bir "agentic" maddesi eklenir.
  3. İsteğe bağlı: vLLM benchmark'ını tekrar denemek, prefill ölçümü.

**Oturum başında:**
1. Docker Desktop'ı aç → `docker compose -f infra/docker-compose.yml up -d qdrant`
2. Ollama çalışmıyorsa `ollama serve`. Cevap modeli `qwen3:4b-instruct`, hakem `gemma3:12b` (yalnızca tam eval'de).
3. Ortamın sağlam olduğunu doğrula:
   - `uv run pytest` (154 test geçmeli; RAGAS kurulu değilse 4'ü atlanır)
   - `uv run python -m eval.run --fast` (varsayılan `hybrid_en`, 18 makale, 49 soru, derinlik 20: Recall@5 0,780, MRR 0,539, evidence recall@5 0,593 çıkmalı; D51)

**Bilinen hatalar ve sınırlamalar:**
- **Büyük tablolar neredeyse kopya parçalara bölünüyor:** Self-RAG Tablo 2, uzun altyazıyı ve başlığı tekrarlayan 22 parçaya bölünmüş; ne dense ne BM25 doğru parçayı ayırt edebiliyor (q08). Olası çözüm: parçalarda altyazıyı kısaltmak. Ölçülerek denenecek.
- **Sayfa düzeyindeki Recall iyimser:** Doğru sayfanın yanlış chunk'ı da isabet sayılıyor (q08, q09: tabloyu anlatan paragraf geldi, tablo gelmedi). D28.
- **4B model bazı cevaplarda yanlış:** q14 (E5'in yöntemini vermiyor), q12 (üç "Multi"den biri yanlış). q16 çevirili aramayla düzeldi (D32). Etiket geçerli, iddia yanlış; otomatik sayımlar yakalamıyor → Aşama 7 (RAGAS faithfulness), Aşama 9 (daha büyük model).
- **Model bazen kısmi cevabın sonuna "Dokümanda bulamadım." ekliyor:** Prompt'taki "yalnızca bu cümle" kuralına uymuyor. Ölçümde `partial` olarak ayrılıyor; prompt düzeltmesi ölçümle yapılmalı.
- **Model kaynak etiketini bozabiliyor:** `bge_m-3` (doğrusu `bge_m3`). `check_citations` yakalıyor.
- **RRF tek listede bulunan chunk'ı geriye itiyor:** q11 yalnızca dense'te (6.) vardı, hibritte ilk 10'dan düştü (D31). Aynı motoru iki kola koymak ona fazladan oy verir (hybrid_en, D32).
- **Çeviri hataları ve kelime uyuşmazlığı:** q11 "deneme" → "trial"; q07/q16 "uyum" → "alignment" (makale "agreement" diyor). Ham çeviri düzeltilmeden ölçüldü (D32).
- **Büyük şekil chunk'ları bölünürken altyazı tekrarlanmıyor** (Aşama 3'ten açık).
- **ARES Tablo 6'nın 4 chunk'ı 512 sınırını ~35 token aşıyor:** Geniş tablo; sütun başlığı satırı 332 token. Kabul edildi (D34). Çözüm, tablo ayırıcılarını sıkıştırmak; ölçülerek yapılmalı.
- **Kardeş makaleler dikkat dağıtıyor:** q05'te mE5 chunk'ları E5'in sayfasını bağlamdan itti (D34).
- **Çeviri modeli bazen uyduruyor:** q42'de soruyu çevirmek yerine yanlış bir cevap yazdı (D35). Guardrail adayı.
- **RAGAS hakemi de yanılıyor:** q22'de bağlamda yazan "W = 4096" iddiasını reddetti (D39).
- **RAGAS bağımlılığı `openai`'yi 3.3'e düşürdü:** instructor `jiter<0.15` istiyor; uygulama çalışıyor ama ileride çakışabilir (D39).
- ~~Büyük/küçük harfe duyarlılık~~ → Çözüldü (D47): truecasing, küçük harfli sorularda evidence recall@5 0,493 → 0,707. Test: `uv run python -m eval.robustness`.
- **Qwen Çinceye kayabiliyor:** 14B'de q02 cevabı tamamen bozuldu (D48); G2 çıktı doğrulama adayı.
- **Qwen bazen Çince token sızdırıyor:** q01 cevabında "检索" (D38).
- **Tablo cevapları zayıf:** Arama tabloları buluyor ama cevaplar 2/10 doğru. Bölünmüş tablolarda gereken satır bağlamda olmuyor; model satır okumada hata yapıyor (D36).
- **Şekil ve karşılaştırma soruları zayıf:** Şekil sorularında R@1 = 0 (8 soru); karşılaştırmalarda R@5 0,438 (D35).
- **Eval seti İngilizce terim ağırlıklı:** BM25'i kolaylaştırıyor olabilir; Aşama 7'de terimsiz doğal Türkçe sorular eklenmeli. D30.
- **Hızlı eval Qdrant gerektiriyor:** CI'da henüz çalışmıyor (Aşama 7'de bellekteki Qdrant veya önceden hesaplanmış vektörlerle çözülecek).
- Docling'in testlerde verdiği 3 DeprecationWarning zararsız (Docling'in kendi kodundan).

**Diskte bekleyen, kullanıcı kararı gereken** (boş alan ~23 GB):
- `gemma3:12b` (8,2 GB): tam eval hakemi, tutuluyor.
- bge-m3 modeli ve koleksiyonu (~2,3 GB). Koleksiyon hâlâ eski 5 makaleyle kurulu; Aşama 7'de karşılaştırma yapılacaksa yeniden indekslenmeli.
- Reranker modelleri: bge-reranker-v2-m3 ~2,3 GB, MiniLM ~90 MB (D33, varsayılan kapalı).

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

### G1 — LangGraph agentic akış
- Akış: planla → ara → "sonuç yeterli mi?" → (hayır: sorguyu yeniden yaz, tekrar ara; en fazla N deneme) / tablo oku / iki makaleyi karşılaştır → cevap.
- Düğümler, temel sürümdeki retrieval fonksiyonlarını kullanır.
- Eval: temel RAG ile agentic akış karşılaştırılır (özellikle karşılaştırma ve tablo sorularında). Ek gecikme de ölçülür.
- **DECISIONS.md:** LangGraph nedir? Düğüm, kenar ve durum (state) kavramları. Basit zincir neden yetmedi?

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

- Küçük yerel model hangisi olacak (Türkçe kalitesi göz önüne alınarak)? Şu an: `qwen3:4b-instruct` (D27). Alternatifler `gemma3:4b`, `llama3.2:3b`; karar Aşama 9'da eval ile verilecek.
- ~~qwen3:4b düşünme gecikmesi~~ → Ölçüldü (88 sn'ye kadar), OpenAI uyumlu API'de güvenilir biçimde kapatılamadı; `qwen3:4b-instruct`'a geçildi, soru başına ~6 sn (D27).
- Sayfa düzeyindeki Recall iyimser: doğru sayfa, yanlış chunk (D28). Cevabı içeren chunk'ın getirilmesini ölçen ek bir ölçüt eklenmeli mi?
- RAGAS hakem modeli: varsayılan olarak ücretsiz bir seçenek (daha büyük bir açık model, Colab'da). Ticari model yalnızca isteğe bağlı (bkz. CLAUDE.md, Maliyet kuralı).
- Langfuse: `obs` profili (self-host) mi, Langfuse Cloud mu?
- ~~Çeviri gerekli mi?~~ → Evet: BM25'in MRR'si 0,485 → 0,646, tam cevap 10 → 13/16; bedeli ~0,8 sn çeviri (D32). Terimsiz doğal Türkçe sorularla (Aşama 7) yeniden ölçülecek.
- ~~Hibrit mi, dense mi?~~ → Çevirili hibrit (dense TR + BM25 EN), D32. RRF ağırlıkları 16 soruda ayarlanmadı (aşırı uyum riski); büyüyen eval setiyle yeniden bakılabilir.
- fastembed BM25 (kök bulmalı) ile bizim BM25'in (sayıları bölmeyen) karşılaştırması: isteğe bağlı deney (D29).
- Şekiller için VLM açıklaması gerekecek mi, yoksa caption yeterli mi? (Şekil sorularının eval sonucuna göre karar verilecek.)
- ~~Derlem konusu~~ → RAG / arama / LLM makaleleri (bkz. DECISIONS D8). Sıradaki CC BY adaylar: ReAct (2210.03629), Chain-of-Thought (2201.11903), vLLM/PagedAttention (2309.06180).
- ~~OCR testi için taranmış sayfa~~ → OCR kapsamdan çıkarıldı (D49).
