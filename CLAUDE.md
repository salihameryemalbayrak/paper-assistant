# Proje: Kaynaklı Makale Asistanı (RAG)

## Amaç
Açık erişimli bilgisayar/yapay zekâ makaleleri üzerinde Türkçe soru-cevap yapan, cevabı **kaynak sayfa ve bölümle birlikte** gösteren bir asistan.
Bu bir öğrenme ve gösterim projesi. Hedef üç şey:
- çalışan bir sistem,
- ölçülmüş sonuçlar,
- **yaygın teknolojiler** ile kurulmuş, derinlemesine anlatılabilir bir mimari.

Aşama aşama yol haritası: `PLAN.md`.

## Tasarım ilkesi
Zorluk modelde değil **aramada**. Hedef, küçük bir yerel model (3–4B) ile iyi sonuç almak. Projenin yıldızları hibrit arama, doğru chunking, kaynak gösterme ve eval.

## Kapsam
**Temel sürüm (öncelik):**
- PDF işleme: metin, tablo, şekil (dijital PDF; OCR kapsam dışı, DECISIONS D49). Sayfa ve bölüm metadata'sı korunur.
- Embedding + Qdrant, BM25 ile hibrit arama, TR→EN sorgu çevirisi. Reranker ölçüldü, varsayılan kapalı (D33).
- Kaynaklı cevap üretimi. Kaynakta yoksa "Dokümanda bulamadım." denir.
- Eval seti + otomatik metrikler.
- Langfuse ile iz kaydı.
- Docker Compose, Streamlit arayüz, FastAPI.
- GitHub Actions: ruff + pytest + hızlı eval.

**Genişletilmiş sürüm:**
- LangGraph ile cevap akışı: ret gelince daha fazla bağlamla bir kez daha cevap; karar deterministik (D56).
- Küçük bir MCP sunucusu (arama aracını dışa açar, D50).

## Teknoloji seçimleri
- **Dil ve altyapı:** Python 3.11+, FastAPI, Pydantic (`pydantic-settings`), paket yönetimi `uv` (`uv.lock` ile sabit sürümler).
- **Orkestrasyon:**
  - Temel sürüm baştan **LangChain** ile kurulur: prompt şablonları, `ChatOpenAI` (+ `base_url`), retriever'lar, zincir.
  - Cevap akışı (ret gelince tekrar deneme) **LangGraph** ile kurulur.
  - LlamaIndex kullanılmaz (LangChain ile aynı işi yapar; ikisini birden kullanmak gereksiz).
- **Vektör DB:** Qdrant (LangChain entegrasyonu).
- **Hibrit arama:** BM25 + dense, birleştirme RRF ile.
- **Embedding / reranker:** Hugging Face `sentence-transformers` ile çok dilli, küçük modeller (ör. bge-m3 / multilingual-e5-small, bge-reranker). Seçim eval ile doğrulanır.
- **Gözlemlenebilirlik:** Langfuse (LangChain callback entegrasyonu).
- **Eval:** RAGAS (yerel hakem) + kendi Recall@k / MRR / evidence recall betiklerim.
- **Arayüz:** Streamlit.
- **Konteyner:** Docker Compose. Profiller:
  - `dev`: Ollama (test edilmedi)
  - `gpu`: vLLM (test edilmedi)
  - `obs`: Langfuse
- **CI:** GitHub Actions.
- LangChain API'si hızlı değişir. Sürümler sabitlenir; bir bileşenin davranışı tahmin edilmez, dokümantasyondan doğrulanır.
- `langchain-community` kullanılmaz (bakımı bırakılıyor). `langchain-classic` yalnızca `EnsembleRetriever` için kullanılır. Yeni bir bileşen eklenmeden önce paketinin bakım durumu ve kaynak kodundaki varsayılan davranışı kontrol edilir (ör. Qdrant entegrasyonunda IDF varsayılan olarak kapalı, bkz. DECISIONS D29).

## Dil stratejisi (Türkçe soru, İngilizce makale)
BM25 kelime eşleşmesine dayanır; Türkçe sorgu İngilizce metinle eşleşmez. Bu yüzden arama şöyle çalışır:
- LLM soruyu İngilizceye çevirir.
- BM25 İngilizce sorguyla çalışır.
- Dense arama TR ve EN sorgularla çalışır.
- Sonuç listeleri RRF ile birleştirilir.
- Cevap Türkçe yazılır; doğrudan alıntılar orijinal dilde kalır.
- Çevirinin katkısı ve gecikme bedeli eval ile ölçülür (çeviri açık/kapalı karşılaştırması).

## Tablolar ve şekiller
- Şekiller ingest sırasında altyazılarıyla metne çevrilir ve "şekil" tipi chunk olarak indekslenir.
- Tablolar Markdown'a çevrilip "tablo" tipi chunk olur.
- Sorgu anında görsel model çalışmaz.
- PDF ayrıştırıcı: Docling (PyMuPDF ile karşılaştırıldı, D16).

## Kaynak gösterme
- Format: `[kısa_ad, s.7, §3.2]`. Her iddia en az bir kaynağa bağlanır.
- Kaynak bulunamazsa sabit cümle: "Dokümanda bulamadım."
- Cevaptaki kaynakların gerçekten getirilen chunk'larda olduğu otomatik kontrol edilebilir olmalı.

## Model sunucusu kuralı
Kod yalnızca OpenAI uyumlu bir API'ye konuşur. Model sunucusu ortam değişkenleriyle değişir:
- `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`
- Projede Ollama kullanılıyor; başka bir OpenAI uyumlu sunucu (vLLM, ticari API) **kodda değişiklik gerektirmeden** kullanılabilir, ama denenmedi.
- Model adı veya adres koda gömülmez.
- Yerel modelde, düşünme modu güvenilir biçimde kapatılamayan hibrit ("thinking") modeller yerine instruct sürümü kullanılır (ör. `qwen3:4b-instruct`; gerekçe ve ölçüm: DECISIONS D27).

## Ortam kısıtları
- **Geliştirme:** MacBook Air M4 (16 GB, 256 GB SSD). Diske dikkat: Docker disk sınırı koy, `ollama` modellerini temizle, büyük veriyi git'e koyma.
- Docker imajları hem arm64 hem amd64'te çalışmalı (arm64 Mac'te, amd64 CI'da build ediliyor).
- **Langfuse:** Self-host (Postgres, ClickHouse, Redis, MinIO; ~3 GB bellek) ayrı `obs` profilinde çalışır. `LANGFUSE_*` değişkenleri yoksa kod iz göndermeden sorunsuz çalışır.

## Maliyet kuralı
- **Varsayılan: her şey ücretsiz.** Proje hiçbir ücretli servis kullanılmadan baştan sona tamamlanabilir olmalı.
- Ücretli seçenekler (ticari LLM API'si, ücretli hakem LLM, kiralık GPU) yalnızca **isteğe bağlıdır** ve kullanılmadan önce bana sorulur.
- Ücretli bir API anahtarı kullanılacaksa:
  - önce sağlayıcının panelinde harcama limiti konur,
  - anahtarla bir şey çalıştırılmadan önce tahmini maliyet söylenir.
- Ücretsiz seçenekler tercih edilir: yerel modeller ve yerel hakem, Langfuse self-host, açık (public) GitHub reposunda Actions.

## Veri ve lisans kuralları
- Derlem 15–30 makaleden oluşur. Yalnızca **CC-BY / CC0** lisanslı makaleler kullanılır. arXiv'in varsayılan lisansı yeniden dağıtıma izin vermez; lisans makale sayfasından kontrol edilir.
- Her makalenin lisansı `data/SOURCES.md` dosyasına kaydedilir (başlık, URL, lisans).
- Ham PDF'ler ve indeks verisi git'e girmez (`.gitignore`). Veriyi indiren/işleyen betikler paylaşılır, verinin kendisi paylaşılmaz.

## Değerlendirme (eval-first)
- **Eval seti:** Küçük; hedef 40–60 soru. Her soruda soru, beklenen cevap, kaynak sayfa ve ifade biçimi (`term` / `paraphrase` / `inference`) bulunur. Sonuçlar ifade biçimine göre de ayrı raporlanır.
  - **Doğrulama:** İlk 20 soru elle doğrulandı (`verified: true`). Sonrakilerin taslağını Claude yazar ve elle değil **kanıtla** doğrulanır:
    - Her kaynak sayfa için o sayfanın ayrıştırılmış metninden birebir alıntı (`evidence`).
    - "Dokümanda yok" sorularında belgede geçmemesi gereken kelimeler (`absent_terms`).
    - Kontrol `uv run python -m eval.check_evidence` ile yapılır; yeni soru eklenince çalıştırılır ve hata vermeden commit edilmez.
    - Sonuç dosyaları kaç sorunun elle, kaçının kanıtla doğrulandığını yazar (D35).
- **Soru türleri ve hedef dağılım:** tek sayfa (~15), tablo (~10), şekil (~8), iki makale karşılaştırma (~8), "dokümanda yok" (~8).
- **Eval iki katmanlıdır:**
  - *Hızlı eval:* Yalnızca retrieval ölçülür, LLM çağrılmaz (Recall@k, MRR). Her değişiklikte ve CI'da çalışır.
  - *Cevap eval:* LLM tüm soruları cevaplar; doğru ret, uydurma kaynak etiketi ve gecikme sayılır. Retrieval veya prompt değişikliğinde çalışır.
  - *Tam eval:* RAGAS ile answer accuracy (beklenen cevaba göre doğruluk; ana ölçüt, D40), faithfulness (cevap kaynağa sadık mı) ve answer relevancy. Sonucu değiştiren cevaplar ayrıca elle okunur.
- RAGAS'ın hakem LLM'i sabit tutulur; adı her sonuçla birlikte yazılır.
- Retrieval veya prompt değişikliği ölçüm olmadan birleştirilmez.
- Rapor edilen her sayı gerçek ölçümden gelir. Ölçülmemiş sayı yazılmaz; donanım ve model adı her sonuçla birlikte belirtilir.
- Her sonuç dosyasının adı, sonucu değiştiren tüm seçenekleri içerir (tarih, retriever, model). Eski bir sonuç yeni bir çalıştırmayla asla ezilmez.
- **Model karşılaştırması:** küçük (4B) ve büyük (14B) yerel model, aynı arama ve bağlamla; doğruluk, hız ve bellek açısından (D48).

## Çalışma kuralları (öğrenme odaklı)
Kodun tamamını sen yazarsın. Ben kodu okuyup anlayacağım, sorular soracağım ve gerekirse müdahale edeceğim. Amaç yetkinlik kazanmak ve projeyi derinlemesine anlatabilmek, bu yüzden:
- Her aşamada ne yaptığını ve neden öyle yaptığını açıkla (özellikle chunking, hibrit arama, reranking, eval metrikleri, LangGraph akışı). Açıklamalar yeterince detaylı olsun; LangChain/LangGraph'ı daha önce kullanmadım.
- Hazır bir LangChain bileşeni kullandığında (ör. hibrit retriever, reranker sarmalayıcı) içeride ne yaptığını da açıkla (ör. RRF formülü, cross-encoder mantığı). "Kütüphane yapıyor" cevabı yetmez.
- Önemli tasarım tercihlerinde alternatifleri ve gerekçeyi kısaca belirt ve `docs/DECISIONS.tr.md` dosyasına "neden bu seçim" notu olarak ekle. Bu dosya benim çalışma notum olacak.
- Hata çıktığında düzeltmeden önce nedenini anlat.
- Her aşama sonunda beni 2–3 kısa soruyla yokla (akış nasıl çalışıyor, bir parametre değişirse ne olur). Cevaplarım yanlışsa düzelt.
- Ben "bunu açıkla" veya "bunu ben yazayım" dersem o bölümde buna uy.
- Önce uçtan uca çalışan basit bir sürüm, sonra katman katman geliştirme. Gereksiz soyutlama ve erken optimizasyon yok.
- Bilmediğin bir sürüm veya API davranışını tahmin etme; dokümantasyona bak veya bana söyle.
- Commit ve push'u ben yaparım; her adım sonunda commit **ve push** komutlarını ver (`git push` dahil), ardından CI'ın yeşil olduğunu kontrol etmemi hatırlat.

## Kod kuralları
- Python 3.11+, tip ipuçları, `ruff` + `pytest`.
- Yapılandırma ortam değişkenleri ve tek bir ayar modülü (`app/config.py`) ile yapılır. Sırlar (API anahtarı) koda veya git'e girmez; `.env.example` güncel tutulur.
- Türkçe metin işleme: Unicode normalizasyonuna ve Türkçe karakterlere (ı, İ, ş, ğ) dikkat et; testlere Türkçe örnek ekle.
- Her adımda çalıştırılabilir bir komut ve kısa bir README bölümü bırak.
- Veriyi sessizce bozabilecek her adım (token sınırı aşımı, tanınmayan kaynak etiketi, boş sonuç) bir sayaç yazdırır ya da test edilir. Örnek: `ingest/index.py` sınırı aşan chunk sayısını yazdırır (DECISIONS D24).
- **Dil kuralı:**
  - İngilizce: README, kod, kod yorumları, commit mesajları.
  - Türkçe: `docs/DECISIONS.tr.md` ve `PLAN.md`.
  - `README.tr.md`: `README.md`'nin Türkçe karşılığı. README değişince aynı commit'te o da güncellenir; yeni iddia eklenmez, yalnızca çeviri.
  - `docs/DECISIONS.md`: `docs/DECISIONS.tr.md`'nin İngilizce çevirisi. Yeni karar ya da değişiklik aynı commit'te ona da çevrilir; ayrışırsa Türkçe asıldır.

## Repo yapısı
```
app/            # FastAPI, retrieval, cevap zinciri ve grafı, MCP sunucusu, LLM istemcisi, config
ingest/         # PDF işleme, chunking, indeksleme
eval/           # eval seti, metrikler, eval betikleri
ui/             # Streamlit arayüz
infra/          # Dockerfile, docker-compose.yml (dev/gpu/obs profilleri)
.github/        # GitHub Actions iş akışları
data/           # SOURCES.md (veri git'e girmez)
docs/           # DESIGN.md, DECISIONS.md (EN), DECISIONS.tr.md (TR), benchmark sonuçları, görseller
tests/          # pytest
```

## Komutlar

| Ne | Komut |
|---|---|
| Kurulum | `uv sync` → `cp .env.example .env` → `ollama pull qwen3:4b-instruct` |
| Günlük başlangıç | Docker Desktop'ı aç → `docker compose -f infra/docker-compose.yml up -d qdrant` → `ollama serve` |
| LLM bağlantı testi | `uv run python -m app.llm "Merhaba"` |
| Testler | `uv run pytest` |
| Lint + format kontrolü | `uv run ruff check . && uv run ruff format --check .` |
| Veri indirme | `uv run python -m ingest.download` |
| PDF ayrıştırma (Docling) | `uv run python -m ingest.parse` (`--force` ile yeniden) |
| Chunking | `uv run python -m ingest.chunk` → `data/chunks.jsonl` |
| Qdrant başlatma / durdurma | `docker compose -f infra/docker-compose.yml up -d qdrant` / `... down` |
| İndeksleme (Qdrant) | `uv run python -m ingest.index` (`--model BAAI/bge-m3` ile başka model) |
| Soru sorma (CLI) | `uv run python -m app.ask "soru"` |
| Soru sorma, akış seçimi | `app.ask` `ANSWER_FLOW`'u izler (varsayılan `graph`: ret gelince 10 chunk'la bir kez daha; `chain`: tek cevap). Her zaman graf: `uv run python -m app.graph "soru"` (D56) |
| Hızlı eval (retrieval) | `uv run python -m eval.run --fast` (`--retriever hybrid_en`, `--reranker minilm_en`, `--depth 20`, `--bm25-weight 2`, `--model ...`; varyantlar `app/retrieval.py`, reranker'lar `app/rerank.py`) |
| Eval sorularının kanıt kontrolü | `uv run python -m eval.check_evidence` (ifade biçimi: `uv run python -m eval.check_phrasing`) |
| Cevap eval (LLM) | `uv run python -m eval.run --answers` (retriever `.env`'deki `RETRIEVER`; tek seferlik: `RETRIEVER=dense uv run ...`; bağlam boyutu `CONTEXT_K=8`; kanıt bağlamda garantili: `--oracle`, D51, yalnızca `ANSWER_FLOW=chain` ile; prompt sürümü `PROMPT_VERSION=v2`, D53; akış `ANSWER_FLOW`'dan, D56: 2026-12-03 öncesi sonuçlarla karşılaştırmada `ANSWER_FLOW=chain`) |
| Dayanıklılık testi (küçük harfli sorular, LLM) | `uv run python -m eval.robustness` → `docs/benchmarks/robustness/` |
| Model karşılaştırması (cevap) | `LLM_MODEL=<model> uv run python -m eval.run --answers --stored-translations` (kayıtlı çeviriler: bellekte tek model; D48) |
| LLM hız ölçümü | `uv run python -m eval.llm_speed build docs/benchmarks/answers/<dosya>.json` → `uv run python -m eval.llm_speed run` (Docker kapalıyken; takas sonuçla birlikte yazılır) |
| Eval sorularını çevirme | `uv run python -m eval.translations` → `eval/translations.jsonl` (elle kontrol edilir) |
| Tam eval (RAGAS, hakem LLM) | `uv run --group eval python -m eval.full docs/benchmarks/answers/<dosya>.json` (`--limit 3` ile deneme; hakem: `JUDGE_MODEL`) |
| Langfuse (iz kaydı) | Bir kez: `uv run python infra/make_secrets.py` → `docker compose -f infra/docker-compose.yml -f infra/docker-compose.obs.yml --profile obs up -d` (arayüz http://localhost:3000; durdurma: aynı komut `... --profile obs down`) |
| CI eval verisi (chunk dosyası, GitHub Release) | Chunking değişince: `uv run python -m eval.ci_data build` → yazdırdığı `gh release create ...` komutu → `eval/ci_data.json`'u commit et |
| API (FastAPI) | `uv run uvicorn app.api:app --port 8000` (dokümantasyon: http://localhost:8000/docs) |
| MCP sunucusu (stdio) | `uv run python -m app.mcp_server`; elle test: `npx @modelcontextprotocol/inspector uv run python -m app.mcp_server` (Node gerekir; `mcp dev` çalışmaz, D50) |
| Arayüz (Streamlit) | API açıkken `uv run --group ui streamlit run ui/app.py` (http://localhost:8501) |
| Servisleri başlatma (Docker) | `docker compose -f infra/docker-compose.yml up -d --build` (Qdrant + API + arayüz; LLM bilgisayarda). Profiller: `dev` (Ollama konteyneri), `gpu` (vLLM), ikisi de test edilmedi; ayrıntı `infra/docker-compose.yml` başı |

## Şimdilik yapılmayacaklar
- Ham makale PDF'lerini repoya koymak
- Eval ölçümü olmadan retrieval veya prompt değişikliği birleştirmek
- Sorgu anında görsel model (VLM) çalıştırmak
- Taranmış PDF'ler için OCR (D49)
- Kimlik doğrulamalı / çok kullanıcılı arayüz
- Kubernetes, canlı demo veya bulut dağıtımı (README'de ekran görüntüsü yeterli)
- LlamaIndex
