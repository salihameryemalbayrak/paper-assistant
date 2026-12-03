# Makale Asistanı: Yapay zekâ makaleleri üzerinde kaynaklı Türkçe soru-cevap

[English](README.md) · **Türkçe**

18 açık erişimli (İngilizce) yapay zekâ makalesi hakkında **Türkçe** soruları cevaplayan bir
retrieval-augmented generation (RAG) asistanı. Model her iddiadan sonra **makale, sayfa ve
bölüm** belirtmeye yönlendiriliyor. Cevaptaki her kaynak etiketi, gerçekten getirilen
chunk'larla karşılaştırılıyor; bağlamda olmayan bir etiket işaretleniyor. Cevap makalelerde
yoksa asistan bunu söylüyor: "Dokümanda bulamadım."

Odak model büyüklüğünde değil, arama ve değerlendirmede: küçük bir yerel model (Qwen3 4B
Instruct, dizüstü bilgisayarda Ollama ile), hibrit arama, sorgu çevirisi ve ölçülmüş bir
değerlendirme seti. Aşağıdaki her sayı gerçek bir çalıştırmadan geliyor: sonuç dosyaları
[`docs/benchmarks/`](docs/benchmarks/) altında. Tek seferlik teşhis denemelerinin sayıları
ise her seçimin gerekçesiyle birlikte [`docs/DECISIONS.tr.md`](docs/DECISIONS.tr.md) dosyasında.
Tasarım kararlarının İngilizce özeti: [`docs/DESIGN.md`](docs/DESIGN.md).

![Web arayüzü: kaynaklı cevaplanmış bir Türkçe soru; her kaynak, modele verilen metin parçasını ve PDF'i ilgili sayfada açıyor](docs/images/ui.png)

## Nasıl çalışıyor

```mermaid
flowchart LR
    subgraph ingest["Hazırlık (çevrimdışı)"]
        pdf["18 PDF<br/>(CC BY 4.0, arXiv)"] --> docling["Docling<br/>metin, tablo, şekil altyazısı"]
        docling --> chunks["1.676 chunk<br/>sayfa + bölüm bilgisi"]
        chunks --> e5["multilingual-e5-small"] --> qdrant[("Qdrant")]
        chunks --> bm25[("BM25<br/>bellekte")]
    end
    subgraph query["Soru (çevrimiçi)"]
        q["Türkçe soru"] --> tc["adları düzelt<br/>qlora → QLoRA"]
        tc --> tr["LLM: çeviri<br/>TR → EN"]
        tc --> d1["dense arama<br/>(TR)"]
        tr --> d2["dense arama<br/>(EN)"]
        tr --> b["BM25<br/>(EN)"]
        d1 & d2 & b --> rrf["RRF birleştirme<br/>kol başına 20 → ilk 10"]
        rrf --> llm["LLM: ilk 5 chunk'tan<br/>[makale, s., §] kaynaklı Türkçe cevap"]
        llm --> refused{"ilk denemede<br/>ret mi?"}
        refused -- "evet: ilk 10 ile<br/>bir kez daha" --> llm
        refused -- hayır --> check["kaynak kontrolü<br/>(etiketler bağlamda olmalı)"]
    end
    qdrant -.-> d1 & d2
    bm25 -.-> b
```

- **Üç kollu hibrit arama:** Türkçe soruyla ve İngilizce çevirisiyle dense arama, çeviriyle
  BM25. Sıralar Reciprocal Rank Fusion (RRF) ile birleştiriliyor; puanları aynı ölçeğe getirmek
  gerekmiyor. BM25 çeviriye ihtiyaç duyuyor (Türkçe kelimeler İngilizce metinle eşleşmez);
  çeviri yanlış olduğunda Türkçe dense kolu çalışmaya devam ediyor.
- **LangGraph ile cevap akışı** ([`app/graph.py`](app/graph.py)): Model ilk 5 chunk'tan
  cevap veriyor; reddederse ilk 10 chunk'la bir kez daha deniyor. Dallanma kararını bir LLM
  değil, cevabın deterministik bir kontrolü veriyor ve en fazla bir kez çalışıyor. Ek bağlam
  yalnızca ihtiyacı olan sorulara gidiyor; diğer sorular hiç değişmiyor.
- **Chunking:** Tablolar bütün kalıyor ya da başlık satırıyla birlikte satır gruplarına
  bölünüyor; şekil altyazıları ayrı chunk oluyor; her chunk "makale başlığı > bölüm"
  altında indeksleniyor.
- **İki katmanlı değerlendirme:** LLM kullanmayan hızlı bir arama eval'i (CI'da, kalite
  eşiğiyle) ve cevapların RAGAS ile yerel bir hakem modelle değerlendirildiği tam eval.
- **Sunum:** FastAPI (`/ask`, `/health`), bir Streamlit sayfası, Docker Compose, isteğe bağlı
  olarak kendi sunucunda çalışan Langfuse ile iz kaydı.

## Sonuçlar

Eval seti: 49 Türkçe soru. Türlerine göre 15 tek sayfa, 10 tablo, 8 şekil, 8 iki makale
karşılaştırması ve 8 "makalelerde yok" sorusu. Her soru ifade biçimine göre de etiketli:
makalenin kendi terimleriyle (`term`), başka kelimelerle (`paraphrase`) ya da hesap veya
birleştirme gerektiren (`inference`). 20 soru elle kontrol edildi. 29 sorunun taslağını bir LLM
yazdı; bunlar, kaynak sayfalardan alınmış birebir kanıt alıntılarıyla otomatik olarak doğrulandı
([D35](docs/DECISIONS.tr.md)). Ortam: 18 makale, 1.676 chunk, MacBook Air M4 (16 GB).

**Arama** (41 cevaplanabilir soru, hepsinin kanıt alıntısı var; multilingual-e5-small, kol
başına 20 sonuç; 2026-12-03'teki tablo chunking değişikliğinden sonra 1.676 chunk,
[D57](docs/DECISIONS.tr.md)):

| Retriever | Recall@5 (sayfa) | Recall@10 | MRR | Evidence recall@5 (chunk) | R@5 `term` | R@5 `paraphrase` | R@5 `inference` |
|---|---|---|---|---|---|---|---|
| Dense, Türkçe sorgu | 0,610 | 0,732 | 0,487 | 0,386 | 0,625 | 0,571 | 0,636 |
| BM25, İngilizce sorgu | 0,695 | 0,829 | **0,563** | 0,362 | **0,844** | 0,643 | 0,545 |
| Dense TR + BM25 EN | 0,768 | 0,866 | 0,510 | 0,520 | 0,719 | 0,893 | 0,682 |
| **Dense TR + dense EN + BM25 EN (varsayılan)** | **0,829** | **0,866** | 0,543 | **0,642** | 0,781 | **0,964** | **0,727** |

Sayfa düzeyindeki recall, doğru sayfadan herhangi bir chunk geldiğinde isabet sayar. Evidence
recall ise cevabın ihtiyaç duyduğu cümlenin ya da tablo satırının gerçekten modele ulaşıp
ulaşmadığını ölçer. 2026-12-02'ye kadar yalnızca LLM'in taslağını yazdığı 25 sorunun kanıt
alıntısı vardı (varsayılan: 0,707). Elle kontrol edilen 16 soruya da alıntı eklendi; bunlar
chunk düzeyinde daha zor ([D51](docs/DECISIONS.tr.md)). Bölünen tablolar eskiden tam altyazıyı ve
başlık satırını her parçada tekrarlıyordu ve her parçaya tek satır sığıyordu (Self-RAG'ın
Tablo 2'si birbirinin neredeyse aynısı 22 chunk'a dönüşmüştü). Parçalarda yalnızca altyazının
başlığını tekrarlamak, varsayılanın evidence recall@5'ini 0,593'ten 0,642'ye çıkardı (tablolar
0,65 → 0,75). Aşağıdaki cevap tabloları bu değişiklikten önce (1.734 chunk) ölçüldü.
Değişiklikten sonra varsayılan graf hakeme göre 33/41 aldı; ama yeni "doğru" cevapta bir sayı
yanlış, yani elle okumaya göre sonuç değişmedi ([D57](docs/DECISIONS.tr.md)).

**Cevaplar** (Qwen3 4B Instruct, 5 chunk'tan tek cevap, yani aşağıdaki ikinci deneme olmadan
zincir; hakem: Gemma 3 12B, yerel):

| | Dense TR + BM25 EN | **Varsayılan retriever** |
|---|---|---|
| Cevap makalelerde yokken reddediyor | 8/8 | 8/8 |
| Doğru (beklenen cevaba göre RAGAS answer accuracy ≥ 0,5) | 26/41 | **29/41** |
| Answer accuracy, ortalama | 0,433 | **0,470** |
| Faithfulness (bağlamla desteklenen iddialar) | 0,910 | — (graf için ölçüldü, aşağıda) |
| Answer relevancy | 0,877 | — (graf için ölçüldü, aşağıda) |
| Soru başına gecikme, ortanca (çeviri + arama + cevap) | 10,1 sn | 9,9 sn |

Hakem, 41 cevabın 37'sinde elle verilen etiketlerle aynı kararı verdi (Dense TR + BM25 EN
koşusu, [D40](docs/DECISIONS.tr.md)).

**Küçük ve büyük model** (ikisinde de aynı arama ve aynı 5 chunk, çeviri Qwen3 4B'de sabit;
hakem Gemma 3 12B; [D48](docs/DECISIONS.tr.md)):

| | Qwen3 4B Instruct | Qwen2.5 14B Instruct |
|---|---|---|
| Doğru, tümü (answer accuracy ≥ 0,5, bir hakem hatası elle düzeltildi) | 29/41 | **33/41** |
| Tablolar | 3/10 | **8/10** |
| Hesap ya da birleştirme gerektiren sorular (`inference`) | 6/11 | **11/11** |
| Tek sayfa soruları | **15/15** | 13/15 |
| Cevap makalelerde yokken reddediyor | 8/8 | 8/8 |
| Cevap üretme hızı (Ollama, M4) | 22,8 token/sn | 7,1 token/sn |
| Bellek (Ollama) | 3,2 GB | 9 GB |

İyi bir aramayla 4B model tek sayfa ve başka kelimelerle sorulan sorular için yeterli. 14B
model tablo okumada ve sayıları birleştirmede çok daha iyi, ama 16 GB'lık bir dizüstünde
Docker'ın yanına sığmıyor ve ~3 kat yavaş. İkisi de ücretsiz ve yerel çalışıyor; ticari bir
API ölçülmedi.

**Hatalar nereden geliyor?** Oracle koşusunda her sorunun kanıt alıntılarını içeren chunk'lar
bağlamın başına konuyor (kalan yer normal sonuçlarla 5'e tamamlanıyor). Böylece yalnızca
"kanıt bağlamda mı" değişkeni değişiyor
(`ANSWER_FLOW=chain uv run python -m eval.run --answers --oracle`; [D51](docs/DECISIONS.tr.md)):

| Qwen3 4B Instruct | Gerçek arama | Kanıt garantili (oracle) |
|---|---|---|
| Doğru (answer accuracy ≥ 0,5) | 29/41 | **35/41** |
| Tablolar | 3/10 | **7/10** |
| Şekiller | 4/8 | **7/8** |

12 yanlış cevabın 7'si aramanın kaçırdığı sorulardı (kanıt verilince doğru cevaplandı), 3'ü
modelindi (kanıt bağlamda, yine yanlış), 2'si ikisinin birden. Arama kusursuz olsaydı 4B
model, bugünkü aramayla çalışan 14B modeli (33/41) geçerdi: burada daha iyi arama, 3,5 kat
büyük bir modelden daha fazla kazandırıyor. Kalan model hatalarının çoğu gereksiz ret
(kanıt bağlamdayken "dokümanda yok" demek). Tek koşu, tek hakem.

**Ret gelince bir kez daha dene (LangGraph, varsayılan):** Arama, prompt ve model aynı;
yalnızca reddedilen sorular 10 chunk'la ikinci bir cevap alıyor
(`ANSWER_FLOW=graph`; [D56](docs/DECISIONS.tr.md)):

| Qwen3 4B Instruct | Tek cevap, 5 chunk (zincir) | **Ret gelince tekrar (graf)** |
|---|---|---|
| Doğru (answer accuracy ≥ 0,5) | 29/41 | **32/41** |
| Şekil / tablo | 4/8 · 3/10 | **6/8 · 4/10** |
| Cevap makalelerde yokken reddediyor | 8/8 | 8/8 |
| Bağlamda olmayan etiketle kaynak gösteren cevap | 0 | 0 |
| İkinci denemeye giren soru | — | 19/49 |
| Soru başına gecikme, ortanca / p95 | 9,9 / 22,4 sn | 12,0 / 29,8 sn |

Hiçbir soru kaybedilmedi: ilk denemede cevaplanan 30 soru zincirin cevaplarıyla aynı.
3 kazancın 2'si elle okumaya göre açıkça doğru, 1'i sınırda (bozuk bir sayı). İkinci denemeden
gelen bir cevap daha yanlış ve yanlış olarak sayıldı. Cevabı makalelerde olmayan 8 sorunun
hepsi ikinci denemeye girdi ve yine reddedildi. Tek koşu, tek hakem.

**Güncel varsayılanın faithfulness ölçümü** (graf, 1.676 chunk, üç RAGAS ölçütü;
[D58](docs/DECISIONS.tr.md)): ret olmayan 35 cevapta faithfulness **0,955**, answer relevancy
0,883, answer accuracy 33/41. 1,0'ın altında kalan beş cevabın dördünde gerçekten bağlamda
olmayan bir iddia var (yanlış bir tablo değeri, iki makalenin karıştırılması); bunlardan biri
answer accuracy'den geçmişti, yani iki ölçüt birbirini tamamlıyor. Aynı cevaplar iki kez
puanlandığında 41 sorunun 41'inde aynı answer accuracy çıktı: hakem belirlenimci; koşular
arasındaki ±1 soruluk oynama cevaplardaki küçük değişikliklerden geliyor.

**Ölçülüp vazgeçilenler** (her fikir tutulmadan önce denendi):

| Fikir | Sonuç | |
|---|---|---|
| Her soruya 8 chunk | 30/41'e karşı 29/41 (gürültü payında), 2 uydurma etiket, +%15 gecikme | [D52](docs/DECISIONS.tr.md) |
| Cross-encoder reranker, 41 soruyla yeniden ölçüldü | evidence recall@5 0,593 → 0,589 / 0,598 | [D52](docs/DECISIONS.tr.md) |
| Hesap yapmaya izin veren, ret kuralını daraltan prompt | 29/41 → 29/41, 1 uydurma etiket | [D53](docs/DECISIONS.tr.md) |
| RRF'de BM25'e daha fazla ağırlık (×1,5, ×2, ×3) | evidence recall@5 0,593 → 0,520 / 0,520 / 0,480 | [D54](docs/DECISIONS.tr.md) |
| Karşılaştırmalarda makale başına arama, kusursuz (oracle) router ile | evidence recall@5 0,417 → 0,375; LLM'in yazdığı alt sorgular 0,292 (tek seferlik deneme, 8 soru) | [D55](docs/DECISIONS.tr.md) |

Son satır, grafta neden router olmadığını açıklıyor: router kurulmadan önce ölçülen üst
sınırı bile baseline'ın altında kaldı.

**Bulgular**
- **BM25'i çalıştıran sorgu çevirisi:** İngilizce makaleler üzerindeki Türkçe sorularda
  çeviri MRR'yi 0,485'ten 0,646'ya çıkardı (erken bir 20 soruluk koşu, [D32](docs/DECISIONS.tr.md)).
- **Sayfa düzeyindeki recall iyimser:** Tablolar satır gruplarına bölünüyor; doğru sayfa,
  gereken satır olmadan da gelebilir ([D36](docs/DECISIONS.tr.md), [D37](docs/DECISIONS.tr.md)).
- **Daha iyi arama her zaman daha iyi cevap demek değil:** Bir cross-encoder reranker MRR'yi
  yükseltti ama doğru cevap sayısını artırmadı; bu yüzden varsayılan olarak kapalı
  ([D33](docs/DECISIONS.tr.md)).
- **Faithfulness doğruluk demek değil:** Yanlış tablo satırını okuyan bir cevap bağlama
  tamamen sadık olabilir ve yine de yanlıştır; beklenen cevapla karşılaştıran bir puan bunu
  yakalıyor ([D39](docs/DECISIONS.tr.md), [D40](docs/DECISIONS.tr.md)).
- **Eval seti büyüdükçe kararlar yeniden ölçüldü:** 20 soru ve 5 makaleyle elenen bir
  retriever, 49 soru ve 18 makaleyle varsayılan oldu ([D46](docs/DECISIONS.tr.md)).
- **Adların yazılışına karşı dayanıklı:** Bütün sorular küçük harfle yazıldığında ("qlora",
  "ares"), evidence recall@5 (o sırada kanıt alıntısı olan 25 soruda) 0,707'den 0,493'e düştü;
  bunun başlıca nedeni çevirmenin adları tanıyamamasıydı. Adların olağan yazılışını
  derlemden çıkarılmış bir sözlükle geri getirmek (truecasing) değeri yeniden 0,707'ye çıkarıyor
  ([D47](docs/DECISIONS.tr.md); `uv run python -m eval.robustness`).
- **4B modelin sınırı talimat değil, ifade:** Bir şeyi makaleden farklı adlandıran sorular
  (`mE5small` yerine "en küçük model") tablo bağlamdayken bile reddediliyor. Daha açık bir
  prompt işe yaramadı; 14B model bu soruları cevaplıyor ([D53](docs/DECISIONS.tr.md)).
- **Kalan başlıca zayıflık:** Doğru satırlar bağlamda olsa bile 4B modelle tablo okumak.
  14B model bunun çoğunu çözüyor (tablolar 3/10 → 8/10), ama bu dizüstüne iyi sığmıyor
  ([D38](docs/DECISIONS.tr.md), [D48](docs/DECISIONS.tr.md)).
- **Ölçümler sakin bir makinede yapılmalı:** Docker Desktop, hiç konteyner çalışmasa bile
  ayırdığı 8 GB'ı tutuyor; açıkken model süreleri takas (swap) yüzünden bozuluyordu. Hız
  ölçümleri artık takas etkinliğini de kaydediyor ([D48](docs/DECISIONS.tr.md)).

## Teknolojiler

| Alan | Araçlar |
|---|---|
| Dil / API | Python 3.11+ (3.12 ile geliştirildi), FastAPI, Pydantic |
| LLM orkestrasyonu | LangChain (zincirler, retriever'lar), LangGraph (ret gelince tekrar deneyen cevap akışı) |
| LLM sunucusu | OpenAI uyumlu herhangi bir API, `.env` ile seçiliyor. Kullanılan ve ölçülen: Ollama (yerel). vLLM ve ticari API'ler kod değişikliği gerektirmiyor ama çalıştırılmadı |
| Arama | Qdrant, BM25, Hugging Face `sentence-transformers` (embedding, reranker) |
| Değerlendirme | RAGAS + kendi Recall@k / MRR betikleri |
| Gözlemlenebilirlik | Langfuse |
| Araç protokolü | MCP sunucusu (resmî Python SDK): arama, herhangi bir MCP istemcisi için araç olarak |
| Arayüz / altyapı | Streamlit, Docker Compose, GitHub Actions |

## Hızlı başlangıç

Gerekenler: [uv](https://docs.astral.sh/uv/), [Ollama](https://ollama.com/) ve Docker (Qdrant için).

```bash
# 1. Install dependencies into a local virtual environment (.venv)
uv sync

# 2. Create your local settings file (never committed)
cp .env.example .env

# 3. Start the model server (in a separate terminal) and download a model
ollama serve
ollama pull qwen3:4b-instruct

# 4. Check the LLM connection
uv run python -m app.llm "Merhaba, kendini tanıtır mısın?"

# 5. Download the papers listed in data/SOURCES.md (licenses are re-checked)
uv run python -m ingest.download

# 6. Parse PDFs with Docling into data/parsed/ (first run downloads layout models)
uv run python -m ingest.parse

# 7. Split parsed elements into retrieval chunks (data/chunks.jsonl)
uv run python -m ingest.chunk

# 8. Start the Qdrant vector database (dashboard: http://localhost:6333/dashboard)
docker compose -f infra/docker-compose.yml up -d qdrant

# 9. Embed the chunks and write them to Qdrant (first run downloads the embedding model)
uv run python -m ingest.index

# 10. Fast eval: retrieval metrics (Recall@k, MRR) on the eval set, no LLM call
uv run python -m eval.run --fast

# 11. Ask a question: answer in Turkish with [paper, page, section] citations
uv run python -m app.ask "Ragas bir RAG sistemini hangi boyutlarda değerlendirir?"
```

Hızlı eval sonuçları, model, donanım ve git commit bilgisiyle birlikte
`docs/benchmarks/fast_eval/` altına kaydediliyor.

Model sunucusu yalnızca ortam değişkenleriyle ayarlanıyor (`LLM_BASE_URL`, `LLM_MODEL`,
`LLM_API_KEY`). OpenAI uyumlu herhangi bir sunucu, kod değiştirmeden yalnızca `.env`
düzenlenerek kullanılabilir; bu projede yalnızca Ollama kullanıldı.

## HTTP API

```bash
uv run uvicorn app.api:app --port 8000   # Qdrant and the LLM server must be running
```

- `POST /ask`, `{"question": "..."}` ile çağrılır ve şunları döndürür: cevap, cevabın türü
  (answer / partial / refusal), İngilizce sorgu, kaynaklar (etiket, makale, sayfalar, bölüm,
  metin), bağlamda olmayan kaynak etiketleri ve `attempts` (cevap daha fazla chunk'la
  yapılan ikinci denemeden geldiyse 2).
- `GET /health` vektör indeksini kontrol eder (`{"status": "ok", "chunks": 1676}`).
- Etkileşimli dokümantasyon: http://localhost:8000/docs

Cevap akışını `ANSWER_FLOW` belirler: `graph` (varsayılan, ret gelince bir kez daha dener) ya
da `chain` (tek cevap). Aynı ayar CLI'ı ve cevap eval'ini de yönetir.

```bash
curl -s -X POST localhost:8000/ask -H 'Content-Type: application/json' \
  -d '{"question": "QLoRA hangi üç yenilikle bellek tasarrufu sağlıyor?"}'
```

## Web arayüzü (Streamlit)

```bash
uv run uvicorn app.api:app --port 8000          # 1. the API (see above)
uv run --group ui streamlit run ui/app.py       # 2. the page: http://localhost:8501
```

Soruyu Türkçe sorarsın. Cevap şunlarla birlikte gelir: bir rozet (kaynaklı cevap / kısmi /
bulunamadı), bağlamda olmayan bir kaynak etiketi varsa uyarı, cevap ikinci denemeden geldiyse
bir not ve kaynaklar. Her kaynak, modele verilen metin parçasını açar ve makalenin PDF'ine
ilgili sayfada bağlantı verir. Sayfa, API'nin ince bir istemcisi (`API_URL`, varsayılan
`http://localhost:8000`) ve hiçbir model yüklemez.

## MCP sunucusu (diğer LLM uygulamaları için arama aracı)

Hibrit arama bir [MCP](https://modelcontextprotocol.io) sunucusu olarak da sunuluyor. Böylece
herhangi bir MCP istemcisi (bir ajan, bir IDE, bir masaüstü sohbet uygulaması) makalelerde
arama yapıp kaynak gösterebilir. Sunucunun cevap yazan kendi LLM'i yok: kaynaklı metin
parçalarını döndürüyor, cevabı istemcinin modeli yazıyor. Yalnızca TR → EN sorgu çevirisi
ayarlanan LLM'i çağırıyor.

| Sunulan | Döndürdüğü |
|---|---|
| araç `search(question, k=5)` | soru (adları düzeltilmiş), İngilizce sorgusu ve en iyi `k` metin parçası (`[qlora, s.4, §3]` gibi etiket, makale, sayfalar, bölüm, metin, PDF bağlantısı), en iyisi başta |
| kaynak `papers://list` | 18 makale: kısa ad, başlık, arXiv id, bağlantı |

```bash
uv run python -m app.mcp_server     # stdio server: a client starts it as a subprocess
```

Qdrant ve LLM sunucusu çalışıyor olmalı. Embedding modeli ilk aramada yükleniyor (Apple M4'te
~12 sn), sonraki aramalar bir saniyenin altında. Elle denemek için
[MCP Inspector](https://github.com/modelcontextprotocol/inspector)'ı aç (Node.js gerekir):

```bash
npx @modelcontextprotocol/inspector uv run python -m app.mcp_server   # browser UI
# or without a browser:
npx @modelcontextprotocol/inspector --cli uv run python -m app.mcp_server \
  --method tools/call --tool-name search --tool-arg "question=Self-RAG hangi yansıtma tokenlarını kullanıyor?"
```

`uv run mcp dev app/mcp_server.py` burada çalışmıyor: dosyayı yoluyla yüklediği için `app`
paketi içe aktarılamıyor.

**Claude Desktop:** Sunucuyu `~/Library/Application Support/Claude/claude_desktop_config.json`
dosyasına ekle (macOS), sonra uygulamadan tamamen çık (⌘Q) ve yeniden aç. Mutlak yollar
kullan: Dock'tan açılan uygulamalar kabuğundaki `PATH`'i görmez ve çalışma dizini proje
olmalıdır.

```json
{
  "mcpServers": {
    "paper-assistant": {
      "command": "/opt/homebrew/bin/uv",
      "args": ["--directory", "/path/to/repo", "run", "python", "-m", "app.mcp_server"]
    }
  }
}
```

![Claude Desktop, MCP üzerinden paper-assistant arama aracını çağırıyor ve [makale, sayfa, bölüm] kaynaklarıyla Türkçe cevap veriyor](docs/images/claude_desktop_mcp.png)

Elle kontrol edildi: QLoRA'nın belleği nasıl azalttığı Türkçe sorulduğunda Claude
`papers://list`'i okudu, `search`'ü çağırdı ve `[qlora, s.5, §3 ...]` gibi kaynaklarla cevap
verdi; her iddia belirtilen sayfada bulundu. Oradaki cevap kalitesi Claude'a ait, yukarıda
ölçülen Qwen3 4B sonuçlarına değil. Sorular ve getirilen metin parçaları istemcinin model
sağlayıcısına gönderilir. Sunucu kayıtları:
`~/Library/Logs/Claude/mcp-server-paper-assistant.log`.

## Docker ile çalıştırma

Qdrant, API ve web arayüzü konteynerlerde; LLM doğrudan bilgisayarda çalışıyor (Mac'te
Ollama GPU'yu kullanıyor; macOS'taki Docker Desktop konteynerlere GPU veremiyor):

```bash
ollama serve                                               # the LLM, on the host
docker compose -f infra/docker-compose.yml up -d --build   # Qdrant + API + UI
# UI http://localhost:8501 · API http://localhost:8000/docs
```

İndeks hazır olmalı (`uv run python -m ingest.index`, bkz. Hızlı başlangıç). `data/` API
konteynerine salt okunur bağlanıyor; embedding modeli bir volume'a bir kez indiriliyor.

| Profil | Eklediği | Ne zaman | Test edildi mi |
|---|---|---|---|
| _(yok)_ | Qdrant, API, arayüz | varsayılan; LLM bilgisayarda (`host.docker.internal`) | evet (Mac) |
| `dev` | Konteynerde Ollama | Linux / Windows: `DOCKER_LLM_BASE_URL=http://ollama:11434/v1 ... --profile dev up -d` | hayır |
| `gpu` | NVIDIA GPU'da vLLM | Linux / WSL 2: `DOCKER_LLM_BASE_URL=http://vllm:8000/v1 LLM_MODEL=<model> ... --profile gpu up -d` | hayır |
| `obs` | Langfuse | `infra/docker-compose.obs.yml` (bkz. İz kaydı) | evet (Mac) |

`dev` ve `gpu` profilleri, bu projenin çalıştırılmadığı makineler için yazıldı. İmaj
etiketleri ve mimarileri kontrol edildi, servislerin kendisi başlatılmadı.

Durdurma: `docker compose -f infra/docker-compose.yml down`. Langfuse da çalışıyorsa bu komut
"Network infra_default Resource is still in use" uyarısı verir (iki dosya da `infra` ağını
paylaşıyor ki API iz gönderebilsin). Hepsini durdurmak için iki dosyayı birlikte ver:
`docker compose -f infra/docker-compose.yml -f infra/docker-compose.obs.yml --profile obs down`.

İmajlar: API ~2,2 GB (yalnızca CPU'lu PyTorch), arayüz ~0,9 GB (PyTorch yok); arm64 Mac'te,
amd64 CI'da build ediliyor. Docker Desktop'ta bir disk sınırı koy (Settings → Resources) ve
build önbelleğini ara sıra temizle (`docker builder prune`).

## İz kaydı (isteğe bağlı, Langfuse)

Her soru, adım adım (çeviri, her arama kolu, birleştirme, prompt, LLM çağrıları; süreler ve
token sayılarıyla) kendi sunucunda çalışan bir Langfuse'da izlenebilir:

```bash
uv run python infra/make_secrets.py   # once: local secrets + LANGFUSE_* keys in .env
docker compose -f infra/docker-compose.yml -f infra/docker-compose.obs.yml --profile obs up -d
# UI: http://localhost:3000 (login in infra/.env)
```

`.env`'de `LANGFUSE_*` anahtarları yoksa hiçbir şey gönderilmez ve kod aynen çalışır.
Langfuse yığını (web, worker, Postgres, ClickHouse, Redis, MinIO) yaklaşık 3 GB bellek
kullanıyor.

## Geliştirme

```bash
uv run pytest                                      # tests
uv run ruff check . && uv run ruff format --check .  # lint + format check
```

## Proje yapısı

```
app/        # retrieval (dense, BM25, fusion, reranker), translation, answer chain and graph, API, MCP server, tracing
ingest/     # data pipeline: download, parse (Docling), chunk, index (Qdrant)
eval/       # eval set, metrics, fast / answer / full (RAGAS) evals, evidence checks
ui/         # Streamlit page (a client of the API)
infra/      # Dockerfile, docker-compose (Qdrant, API, UI; dev/gpu profiles; Langfuse)
data/       # SOURCES.md with attribution; PDFs, chunks and indexes stay local
docs/       # DESIGN.md (design summary), DECISIONS.md / DECISIONS.tr.md (decision log, EN / TR), benchmarks/, images/
tests/      # pytest suite (runs in CI with fakes: no LLM, no Qdrant)
.github/    # CI: lint + tests, fast eval with a quality gate, Docker builds (amd64)
```

## Veri ve lisans

Kod [MIT Lisansı](LICENSE) ile paylaşılıyor. Makaleler bu lisansa dahil değil; kendi
lisansları olan CC BY 4.0 geçerli. Yalnızca CC BY 4.0 lisanslı makaleler kullanılıyor. Yazarlar, bağlantılar ve yapılan
değişiklikler [`data/SOURCES.md`](data/SOURCES.md) dosyasında listeleniyor. Ham PDF'ler ve
indeksler bu repoda saklanmıyor; onları indirip işleyen betikler paylaşılıyor. CI, chunk
dosyasını bir GitHub Release dosyasından alıyor ([D42](docs/DECISIONS.tr.md)).
