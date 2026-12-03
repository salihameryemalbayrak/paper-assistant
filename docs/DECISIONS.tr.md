# Tasarım kararları

[English](DECISIONS.md) · **Türkçe**

Her karar için:
- **Karar:** ne seçtik
- **Alternatifler:** neleri düşündük
- **Neden:** neden bu seçim
- **Özet:** tek cümlelik özet

Ölçüme dayanan kararlarda sayı, donanım ve model adı birlikte yazılır.

---

## Aşama 0 — İskelet

### D1. Orkestrasyon: LangChain (LlamaIndex değil, çerçevesiz değil)
- **Karar:** LLM çağrıları, prompt şablonları ve retriever'lar için LangChain. Agentic akış için ileride LangGraph.
- **Alternatifler:**
  - **LlamaIndex:** RAG'e odaklı, indeksleme hattının çoğunu hazır veriyor.
  - **Çerçevesiz:** `openai` SDK + kendi kodum.
- **Neden:**
  - LangChain ve LangGraph en yaygın kullanılan LLM çerçeveleri.
  - LangGraph agentic akış için standart hale geldi ve LangChain ile doğal çalışıyor.
  - LlamaIndex aynı işi yapıyor; ikisini birden kullanmak "neden ikisi?" sorusunu doğurur.
  - Çerçevesiz yazmak daha öğretici olurdu ama yaygın bir çerçeveyle deneyim eksik kalırdı. Öğretici yanı korumak için kural şu: hazır bir bileşen kullandığımızda (ör. RRF yapan retriever) içeride ne yaptığını da açıklıyoruz.
- **Özet:** "LangChain'i ekosistemi ve LangGraph ile uyumu için seçtim; ama hazır bileşenlerin içini de biliyorum, örneğin hibrit aramada RRF'yi elle doğruladım."

### D2. Model sunucusu: OpenAI uyumlu API soyutlaması
- **Karar:** Kod yalnızca OpenAI API biçimini konuşur (`ChatOpenAI`). Adres, model ve anahtar ortam değişkenlerinden gelir (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`).
- **Alternatifler:**
  - Her sağlayıcı için ayrı istemci (Ollama'nın kendi kütüphanesi, vLLM'in kendi kütüphanesi…).
  - LangChain'in sağlayıcıya özel sınıfları (ör. `ChatOllama`).
- **Neden:**
  - Ollama, vLLM ve çoğu ticari sağlayıcı OpenAI uyumlu bir uç nokta (`/v1/chat/completions`) sunuyor.
  - Tek istemciyle Mac'te Ollama, GPU'da vLLM ve karşılaştırma için ticari API kullanılabiliyor; **kod değişmeden**, yalnızca `.env` değişerek.
  - Model karşılaştırması (Aşama 9) adil olur: aynı kod, sadece farklı model.
- **Özet:** "Model sunucusunu bir ortam değişkeni haline getirdim; aynı kod Ollama'da, vLLM'de ve ticari API'de çalışıyor, bu yüzden model karşılaştırması tek değişkenli bir deney."

### D3. Paket yönetimi: `uv` + `pyproject.toml` + `uv.lock`
- **Karar:** Bağımlılıklar `pyproject.toml`'da, tam sürümler `uv.lock`'ta. Kurulum `uv sync` ile.
- **Alternatifler:** `pip` + `requirements.txt`, Poetry, conda.
- **Neden:**
  - `pyproject.toml` bugün Python'un standart proje dosyası.
  - `uv.lock` bağımlılıkların bağımlılıklarını da sabitliyor. Mac, Windows ve CI'da birebir aynı ortam kuruluyor.
  - `uv` çok hızlı ve Python sürümünü de kendisi yönetiyor.
  - Hızlı değişen LangChain gibi kütüphanelerde sürüm sabitlemek özellikle önemli.
- **Özet:** "Bağımlılıkları uv ile kilitledim; CI ve diğer makinelerde aynı ortam kuruluyor, 'bende çalışıyordu' sorunu olmuyor."

### D4. Python 3.12
- **Karar:** `.python-version` = 3.12 (makinede 3.14 kurulu olmasına rağmen).
- **Neden:** PyTorch, PDF ayrıştırıcılar ve OCR gibi ağır kütüphaneler en yeni Python sürümüne genellikle gecikmeli destek veriyor. 3.12 hem modern hem geniş destekli. `uv`, 3.12'yi sistem Python'una dokunmadan ayrıca kuruyor.

### D5. Ayarlar: `pydantic-settings`
- **Karar:** Tüm ayarlar tek bir `Settings` sınıfında (`app/config.py`), ortam değişkenlerinden ve `.env`'den okunuyor.
- **Alternatifler:** Kodun içinde `os.environ[...]` dağınık kullanımı.
- **Neden:**
  - Tip kontrolü yapılıyor: yanlış değer, program açılırken anlaşılır bir hatayla yakalanıyor.
  - Zorunlu ayar eksikse program hemen duruyor.
  - API anahtarı `SecretStr` olduğu için loglara sızmıyor.
  - Tüm ayarlar tek yerde.

### D6. Metin normalizasyonu: NFC (NFKC değil) + Türkçe küçük harf
- **Karar:** `normalize_text()` NFC uygular ve PDF artıklarını (birleşik harfler, görünmez karakterler) elle düzeltir. `turkish_lower()` ise I→ı ve İ→i dönüşümlerini doğru yapar.
- **Alternatif:** NFKC. Birleşik harfleri kendiliğinden açar.
- **Neden:**
  - NFKC, makalelerde anlam taşıyan karakterleri de değiştirir (`x²` → `x2`). NFC yalnızca aynı harfin farklı kodlanışlarını birleştirir (`s` + çengel → `ş`).
  - Python'un `lower()` fonksiyonu dilden bağımsızdır: `"I".lower()` → `"i"` (Türkçede `"ı"` olmalı) ve `"İ".lower()` → `"i̇"` (iki karakter).
- **Özet:** "PDF'ten gelen metinde aynı harf farklı byte'larla gelebiliyor; bunu NFC ile birleştirdim. NFKC'yi formülleri bozduğu için kullanmadım."

### D7. Maliyet: varsayılan her şey ücretsiz
- **Karar:** Proje hiçbir ücretli servis olmadan tamamlanabilir. Ticari API, kiralık GPU ve ücretli hakem model yalnızca isteğe bağlı.
- **Neden:** Projenin herkes tarafından ücretsiz olarak yeniden üretilebilmesi. Bu tasarım ilkesiyle de uyumlu: küçük yerel model + iyi arama.

---

## Aşama 1 — Veri

### D8. Derlem konusu: RAG, arama ve LLM makaleleri
- **Karar:** İlk 5 makale: Ragas, Self-RAG, M3-Embedding (bge-m3), E5, QLoRA.
- **Neden:**
  - Projenin kullandığı tekniklerin makaleleri. Eval sorularını yazarken içeriği öğrenmiş oluyorum.
  - Yapıları farklı: kısa (Ragas, 8 sayfa) ve uzun (Self-RAG, 30 sayfa), tablo ağırlıklı (bge-m3, QLoRA), şekil ağırlıklı (Self-RAG).
  - bge-m3 ile E5 aynı konuda: "iki makale karşılaştırma" soruları için doğal bir çift.
- **Sınır:** *Attention Is All You Need*, BERT ve orijinal RAG makalesi arXiv'in varsayılan lisansında; kullanılamadı.

### D9. Lisans: yalnızca CC BY / CC0, otomatik doğrulama
- **Karar:** İndirme betiği her makalenin lisansını arXiv'in OAI-PMH arayüzünden tekrar kontrol ediyor; izin listesinde olmayanı indirmiyor.
- **Alternatif:** Lisansı elle bakıp tabloya yazmak.
- **Neden:**
  - "Açık erişim" ile "açık lisans" aynı şey değil. arXiv'in varsayılan lisansı (`nonexclusive-distrib`) yeniden dağıtıma izin vermiyor.
  - İnsan hatası olmasın diye lisans koddan doğrulanıyor.
  - CC BY-SA ve CC BY-NC de dışarıda: SA, türev işin aynı lisansla paylaşılmasını; NC, ticari olmayan kullanımı şart koşuyor. Bu projede bu belirsizliği istemedim.
  - 18 adaydan 9'u CC BY 4.0 çıktı.

### D10. Sürüm sabitleme (arXiv `v2` gibi)
- **Karar:** `SOURCES.md`'de her makale sürümüyle yazılı (`2309.15217v2`).
- **Neden:** Eval seti "cevap sayfa 7'de" diyor. Yazarlar yeni bir sürüm yüklerse sayfalar kayar ve eval sessizce bozulur. `uv.lock` ile aynı fikir: tekrarlanabilirlik.

### D11. İndirme için standart kütüphane (`urllib`)
- **Karar:** Yeni bağımlılık eklenmedi.
- **Neden:** `httpx` `.venv`'de var ama `langchain-openai`'ın dolaylı bağımlılığı olarak geldi. `pyproject.toml`'da yazmayan bir pakete gizlice bağımlı olmak, o paket kaldırıldığında kodu kırar. Basit bir GET isteği için standart kütüphane yeterli.

---

## Aşama 2 — Eval seti

### D12. Eval-first: soruları sistemden önce yazmak
- **Karar:** 20 soru, arama sistemi yokken yazıldı ve PDF'lerle elle doğrulandı.
- **Neden:** Sistem kurulduktan sonra soru yazılırsa, farkında olmadan sistemin iyi cevapladığı sorular seçilir. Önce "iyi"nin tanımı, sonra sistem.

### D13. Doğru sonucu (makale, sayfa) ile tanımlamak
- **Karar:** Bir arama sonucu, beklenen makalenin beklenen sayfasından geliyorsa "isabet" sayılıyor. Chunk id'si kullanılmıyor.
- **Alternatif:** "Doğru cevap chunk #142'de" gibi chunk düzeyinde etiket.
- **Neden:** Chunk boyutunu defalarca değiştireceğiz. Chunk id'leri her seferinde değişir ve eval seti çöpe gider. Sayfa ise sabit (sürüm sabitlemesiyle birlikte, bkz. D10).
- **Bilinen sınırlama:** Her bilgi için tek bir kaynak sayfa tutuluyor. Bilgi başka bir sayfada da geçiyorsa (ör. q06: s.1 ve s.2), sistem doğru bilgiyi bulsa bile "kaçırdı" sayılabilir. Ölçümlerde sorun olursa şemaya "bu sayfalardan herhangi biri yeterli" seçeneği eklenecek.

### D14. Metrikler: Recall@k ve MRR (elle yazıldı)
- **Recall@k:** Beklenen kaynakların kaçı ilk k sonuçta? Karşılaştırma sorularında iki kaynak var; biri bulunduysa 0,5.
- **MRR:** İlk doğru sonucun sırasının tersi (1., 1/2, 1/3 …), soruların ortalaması. Recall "buldu mu?" diye sorar, MRR "ne kadar yukarıda buldu?" diye. LLM'e yalnızca ilk birkaç sonuç gittiği için sıra önemli.
- **Neden kütüphane yok:** Metriklerin tanımını tam olarak bilmek ve formülünü açıkça gösterebilmek için.
- "Dokümanda yok" soruları bu metriklere girmiyor (bulunacak sayfa yok); Aşama 7'de "doğru reddetme oranı" ile ölçülecek.

### D15. Soru türleri ve tuzak sorular
- **Dağılım:** 6 tek sayfa, 4 tablo, 3 şekil, 3 karşılaştırma, 4 "dokümanda yok". Sonuçlar türe göre ayrı raporlanıyor ("tablo sorularında kötüyüz" gibi tespitler için).
- **Tuzaklar:**
  - q17'de makalede yakın ama farklı bir bilgi var (eğitim süresi var, maliyet yok).
  - q20'de cevap modelin ezberinde var (bge-m3 vektör boyutu, model kartında) ama makalede yok. Ayrıca "1024" makalede başka bir anlamda (girdi uzunluğu) geçiyor.
  - Sistem bu sorularda "Dokümanda bulamadım" demeli; doğru bir rakam bile söylese kaynaksız cevap hata sayılıyor.
- **Ders:** "Dokümanda yok" kontrolünü ilk kez metin aramasıyla yaptım ve arama aracı "1024"ü sessizce kaçırdı. Elle doğrulama bu hatayı yakaladı. "Yok" iddiası, "var" iddiasından daha zor doğrulanıyor.

---

## Aşama 3 — Ingest

### D16. PDF ayrıştırıcı: Docling (PyMuPDF değil)
- **Karar:** Docling 2.152. Ölçüm: `docs/benchmarks/parser_comparison.md` (MacBook Air M4, 5 makale, 99 sayfa).
- **Ölçümler:**

  | | PyMuPDF 2.1 | Docling 2.152 |
  |---|---|---|
  | Süre (99 sayfa) | ~12 sn | ~72 sn |
  | Beklenen 5 başlık | 4/5 | 5/5 |
  | Eval'deki 4 tablo satırı | 0/4 | 4/4 |
  | Altyazı tanıma | yok | var |
  | OCR | ayrıca Tesseract gerekir | dahili |
  | Lisans | AGPL-3.0 | MIT |

- **Neden:**
  - PyMuPDF tabloları buluyor ama içeriğini bozuyor: satırları birleştiriyor, `55.8`'i `558` ve ayrı bir `.` olarak okuyor. Tablo soruları bu çıktıyla cevaplanamaz.
  - PyMuPDF'te başlıklar PDF'in yer imlerinden geliyor; yer imi olmayan Ragas'ta 0 başlık çıktı. Docling başlıkları sayfa düzeninden tanıyor.
  - Docling'in yavaşlığı tek seferlik bir maliyet (ingest bir kez yapılıyor).
- **Bedel:** PyTorch ile ~1 GB kurulum ve model önbelleği.
- **Özet:** "İki ayrıştırıcıyı eval setimin dayandığı tablo satırları üzerinde ölçtüm. PyMuPDF dört tablonun hiçbirini doğru çıkaramadı, ondalık noktaları kaybetti. Docling 6 kat yavaş ama dördünü de doğru çıkardı. Ingest tek seferlik olduğu için doğruluğu seçtim."
- **Ölçüm sırasında yakalanan hata:** İlk çalıştırmada Docling'in q08'i de kaçırdığı görünüyordu. Hata benim kontrol kuralımdaydı ("13B" tek başına bir hücre olmalı sanıyordu; hücre "Our SELF-RAG 13B" idi). Ölçüm kodunu da test etmek gerekiyor.

### D17. Ingest'i iki adıma ayırmak: parse ve chunk
- **Karar:** `ingest/parse.py` (Docling) PDF'i bizim basit öğe formatımıza (`ingest/elements.py`) çevirip `data/parsed/<makale>.jsonl` olarak kaydediyor. Chunking ayrı bir adım olacak ve bu dosyaları okuyacak.
- **Neden:**
  - Chunk ayarlarını defalarca değiştireceğiz. Parse ~70 sn sürüyor, chunking ise bir saniyeden kısa. Parse sonucu bir kez kaydedilip chunking istenildiği kadar yeniden çalıştırılabiliyor.
  - Chunking kodu Docling'e bağlı değil; testleri Docling olmadan çalışıyor.
  - Docling ileride değiştirilirse yalnızca parse adımı etkilenir.

### D18. Bağımlılık grubu: `ingest`
- **Karar:** Docling ayrı bir `ingest` grubunda. Yerelde varsayılan olarak kuruluyor (`[tool.uv] default-groups`); CI'da atlanıyor (`uv sync --no-group ingest` ve `uv run --no-sync`).
- **Neden:** Linux'ta PyTorch, GPU kütüphaneleriyle birlikte birkaç GB indiriyor; her push'ta bunu beklemek CI'ı yavaşlatırdı. Docling gerektiren testler `pytest.importorskip` ile CI'da atlanıyor.
- **Tuzak:** `uv run` çalışmadan önce ortamı varsayılan gruplara göre senkronize ediyor; CI'da `--no-sync` olmasaydı Docling yine kurulacaktı.

### D19. Parse sırasında atılan içerik
- **Sayfa üst/alt bilgileri** (her sayfada tekrar eden "Preprint.", arXiv damgası): aramada gürültü.
- **Kaynakça (References):** "BERT: Pre-training of…" gibi satırlar birçok soruya alakalı görünür ama hiçbirini cevaplamaz. Kaynakçadan sonra gelen **ekler tutuluyor** (QLoRA ve Self-RAG'in önemli tabloları orada).
- **Tablo altyazılarının ayrı kopyası:** Docling tablo Markdown'ının başına altyazıyı zaten ekliyor; ayrı altyazı öğesi de tutulsaydı 71 altyazının 48'i iki kez indekslenecekti. Şekil altyazıları ayrı öğe olarak kalıyor (şeklin altyazıdan başka metni yok).

### D20. Chunking kuralları
- **Boyut:** Hedef ~300, üst sınır 400 **gerçek token** (embedding modelinin tokenizer'ı ile sayılıyor, bkz. D24). Modeller en fazla 512 token okuyor; aradaki pay önek (`passage: `), "başlık > bölüm" satırı ve özel token'lar için. 200 ve 500 gibi alternatifler eval ile denenecek.
  - Ölçülen veri (5 makale): paragraf ortancası 44 kelime (birleştirmek gerekiyor), en büyük tablo 738 kelime (bölmek gerekiyor).
- **Çok küçük ve çok büyük chunk'ın sorunları:** Küçük chunk bağlamı kaybeder ("it outperforms BM25": "it" kim?). Büyük chunk'ın embedding'i birçok konunun ortalaması olur ve hiçbirine net benzemez; LLM'e de alakasız metin gider ("lost in the middle").
- **Sınırlar:** Bir chunk tek bir bölümden ve tek bir sayfadan **başlar**. Paragraflar bölünmez; 400 token'ı aşan paragraf cümle sınırlarından bölünür (LangChain `RecursiveCharacterTextSplitter`, `keep_separator="end"`).
- **Tablolar:** Tek chunk. 400'ü aşarsa satır gruplarına bölünür ve her parçaya altyazı ile başlık satırı tekrar eklenir. Aksi halde `| tr | 45.8 | … | 75.6 |` satırındaki sayıların hangi sütuna ait olduğu bilinemez.
- **Contextual chunk header:** Arama metni (`search_text`) "makale başlığı > bölüm" ile başlıyor; LLM'e ve kullanıcıya giden `text` orijinal kalıyor. Örnek: e5 s.3'teki "we end up with ∼270M text pairs" paragrafında "E5" ya da "CCPairs" geçmiyor; başlık eklenmeden BM25 bu paragrafı bulamaz.
- **Örtüşme:** Yok, çünkü metin paragraf sınırlarından kesiliyor. Yalnızca uzun bir paragraf bölünürken 30 token örtüşme var.
- **Sonuç (gerçek tokenizer ile):** 469 chunk (297 metin, 142 tablo parçası, 30 şekil). Ortanca 227 token. 22 tablo parçası 400'ü aşıyor (en çok 457): bunlar tek bir satırı bile ~250–330 token olan geniş tablolar. Altyazı + başlık + tek satır bölünemiyor; hepsi 512'nin altında kaldığı için kabul edildi.

### D21. Kapsama kontrolü: chunking cevapları kaybetti mi?
- **Kontrol:** Cevabı olan 16 eval sorusunun her biri için, cevabın anahtar ifadesi beklenen sayfayı kapsayan bir chunk'ta var mı? Bu, aramanın ulaşabileceği üst sınır: chunking'de kaybolan bir cevabı hiçbir arama bulamaz.
- **İlk sonuç: 12/16.** İki sebep vardı:
  1. **Sayfa sonunda bölünen paragraflar (q01, q16):** Docling bir paragrafın konumunu birden fazla sayfa olarak (`[2, 3]`) veriyor; biz yalnızca ilkini kullanıyorduk. Düzeltme: Öğeler ve chunk'lar `pages` listesi taşıyor; eval'de bir chunk, beklenen sayfa bu listedeyse isabet sayılıyor. Kaynak da `s.2–3` gibi gösterilebilecek.
  2. **Şeklin içindeki yazılar (q11, q12):** Şekiller atlanıp yalnızca altyazı tutuluyordu; "summer vacation" Self-RAG Şekil 1'in içinde yazıyor. Düzeltme: Docling'in `traverse_pictures=True` ayarıyla şeklin içindeki metinler okunuyor; her şekil "altyazı + [Figure text] …" olarak tek öğe oluyor. VLM gerektirmeyen, ücretsiz bir ara çözüm.
- **Son sonuç: 16/16.**
- **Ders:** Arama kurmadan önce "cevap indekste var mı?" diye bakmak, arama hatası ile veri hazırlama hatasını birbirinden ayırıyor.
- **Açık iyileştirme:** Büyük şekiller (Self-RAG Şekil 1) bölünürken parçalara altyazı tekrar eklenmiyor; eval sonucuna göre karar verilecek.

### D22. Vektör veritabanı: Qdrant sunucusu (Docker)
- **Karar:** Qdrant ayrı bir sunucu olarak Docker'da çalışıyor (`infra/docker-compose.yml`). Veri `data/qdrant/` klasöründe (git'e girmez); konteyner silinse de indeks kalır. Portlar yalnızca `127.0.0.1`'e açık.
- **Alternatifler:**
  - Qdrant'ın gömülü modu (`QdrantClient(path=...)`): Docker gerektirmez, ama gerçek kullanımdaki istemci–sunucu yapısını göstermez ve web paneli yok. Testlerde kullanılabilir.
  - Chroma, FAISS: FAISS bir kütüphane, veritabanı değil (payload/filtre yok). Chroma da yaygın; Qdrant'ı filtreleme, hibrit (dense + sparse) arama desteği ve panelden ötürü seçtim.
- **Sürüm tuzağı:** `langchain-qdrant` 1.2.0, `qdrant-client<1.16` istiyor. İstemci, sunucuyla en fazla bir minor sürüm fark olduğunda uyumluluğu garanti ediyor. Bu yüzden Docker imajı en güncel 1.20 değil, istemciye uyan **v1.15.5**. LangChain entegrasyonu güncellenince ikisi birlikte yükseltilir.
- **Kavramlar:** *Embedding* metni anlamını temsil eden bir vektöre çevirir; *kosinüs benzerliği* iki vektörün yönüne bakar. Qdrant en yakın vektörleri tek tek karşılaştırarak değil, **HNSW** graf indeksiyle bulur (yaklaşık en yakın komşu). Her vektörün yanında bir *payload* (chunk metni, makale, sayfa, bölüm) saklanır.
- **Model başına bir koleksiyon:** e5-small 384, bge-m3 1024 boyutlu vektör üretiyor; aynı koleksiyonda karışamazlar.

### D23. Linux'ta yalnızca CPU'luk PyTorch
- **Sorun:** sentence-transformers PyTorch gerektiriyor ve artık ana bağımlılık (sorgu anında da embedding lazım). Linux'ta PyPI'daki torch, birkaç GB CUDA kütüphanesiyle geliyor; CI ve Docker imajları bunu her seferinde indirecekti.
- **Karar:** `pyproject.toml`'da `[tool.uv.sources]` ile torch, **yalnızca Linux'ta** PyTorch'un CPU deposundan (`download.pytorch.org/whl/cpu`) kuruluyor. macOS PyPI sürümünü kullanmaya devam ediyor (Apple Silicon'da GPU'yu MPS ile zaten kullanabiliyor). `uv.lock` iki sürümü de platform işaretiyle tutuyor (`2.15.0` ve `2.15.0+cpu`).
- **Ayrıntı:** uv'de `sources` yalnızca doğrudan bağımlılıklara uygulanıyor; bu yüzden `torch` listeye açıkça eklendi. `explicit = true`, bu depodan yalnızca torch'un alınmasını sağlıyor.
- **Windows (RTX 3050 Ti):** Orada GPU'lu torch istenirse ayrı bir işaretle eklenebilir. Şimdilik gerek yok, embedding modelleri CPU'da da yeterince hızlı.

### D24. Token sayımı: tahmin değil gerçek tokenizer
- **Bulgu:** İlk indekslemede `ingest/index.py`'nin kontrolü, 362 chunk'tan **29'unun modelin 512 token sınırını aştığını** gösterdi. sentence-transformers uzun metni **hata vermeden keser**: tablonun alt satırları embedding'e hiç girmiyor, aramada görünmez oluyordu.
- **Neden:** Chunking "kelime × 1,3" tahminiyle yapılmıştı. Gerçek/tahmin oranı (ortanca): metin 1,32 (tahmin doğru), şekil 1,56, **tablo 1,77**. Tablolar sayı ve sembol dolu: "0.71" bir kelime ama üç token (`0`, `.`, `71`); `|` ayrı token. Docling'in tablo hizalama boşlukları ise suçlu değildi: temizlemek yalnızca %2 kazandırıyordu (ölçüldü).
- **Karar:** Chunking, embedding modelinin tokenizer'ı ile sayıyor (`tokenizer_counter`). Sayma fonksiyonu `chunk_paper`'a parametre olarak veriliyor; testler tokenizer indirmeden kelime tahminiyle çalışıyor.
- **Model bağımlılığı:** multilingual-e5-small ve bge-m3 aynı XLM-RoBERTa tokenizer'ını kullanıyor (aynı metinde birebir aynı token'lar, doğrulandı). Bu yüzden model seçimi chunk'ları değiştirmiyor.
- **Güvenlik ağı:** `ingest/index.py` her çalıştırmada önek dahil gerçek uzunluğu ölçüp sınırı aşan chunk sayısını yazdırıyor. Düzeltmeden sonra: **0** (en uzun 491).
- **Ders:** Sessiz hatalar en tehlikelisi; varsayımlar (1,3 oranı) veri türüne göre ölçülmeli.

### D25. Retriever kavramı ve embedding modeli seçimi (baseline)
- **Retriever nedir:** LangChain'de "soru al → sıralı `Document` listesi döndür" sözleşmesi (`retriever.invoke(soru)`). `store.as_retriever(search_kwargs={"k": 10})` içeride: soruyu embedding'e çevirir (e5'te `"query: "` önekiyle), Qdrant'a en yakın 10 vektörü sorar, payload'dan `Document` kurar. Eval kodu ve cevap zinciri yalnızca bu arayüzü bilir; Aşama 5'te BM25/hibrit retriever kod değişmeden takılabilir.
- **Ölçüm:** `uv run python -m eval.run --fast [--model ...]`. 16 cevaplanabilir soru, yalnızca dense arama, Türkçe sorgu (çeviri yok), top_k=10. Apple M4, 2026-11-24. Ham sonuçlar: `docs/benchmarks/fast_eval/*.json` (soru başına sıra dahil).

| Model | Recall@1 | Recall@3 | Recall@5 | Recall@10 | MRR | Sorgu gecikmesi (ortanca) | İndeksleme (469 chunk) | Boyut |
|---|---|---|---|---|---|---|---|---|
| multilingual-e5-small | 0,375 | 0,531 | 0,594 | **0,750** | **0,509** | **22 ms** | **11 sn** | ~0,5 GB |
| bge-m3 | 0,312 | 0,594 | 0,625 | **0,750** | 0,477 | 43 ms | 303 sn | ~2,3 GB |

- **Yorum:** 16 soruda tek bir soru Recall'u 0,0625 değiştiriyor; aradaki farklar bu düzeyde, yani **anlamlı değil**. Soru bazında modeller birbirinden farklı soruları kaçırıyor (e5: q01, q12, q13; bge-m3: q11, q13, q15). Bu, ortalamaların küçük eval setinde ne kadar gürültülü olduğunu gösteriyor.
- **Karar:** Varsayılan model **multilingual-e5-small**. Doğruluk eşit, sorgu 2 kat, indeksleme ~27 kat hızlı ve model 4,5 kat küçük. Eval seti 40–60 soruya çıktığında (Aşama 7) yeniden ölçülecek.
- **Zayıf noktalar (Aşama 5–6'nın hedefi):**
  - **Şekil soruları** (e5 Recall@10: 0,33): şekil chunk'ları kısa ve dağınık metinler.
  - **Karşılaştırma soruları**: iki makaleden de chunk getirmek gerekiyor; tek bir Türkçe sorgu genelde bir makaleye yaslanıyor.
  - **Tablo soruları** iyi (1,0): soruda "Tablo 6" gibi ifadeler ve tablo altyazısı eşleşiyor.
- **Bilinen sınırlama:** Sonuç dosyaları, kod henüz commit edilmeden üretildiği için `git_commit` alanında `-dirty` işareti taşıyor.

### D26. Cevap zinciri (LCEL) ve prompt tasarımı
- **LCEL nedir:** LangChain bileşenlerinin hepsi *Runnable*: `invoke(girdi) → çıktı`. `|` operatörü bir bileşenin çıktısını sonrakine bağlar (Unix pipe gibi): `prompt | llm | StrOutputParser()`. Aynı arayüz sayesinde `stream`, `batch` ve Langfuse izleme bedavaya geliyor; retriever değiştirmek tek satır.
- **Zincir:** `RunnableParallel(docs=retriever, question=RunnablePassthrough()).assign(answer=…)`.
  - `RunnableParallel` aynı soruyu iki kola dağıtır: biri retriever'dan geçer, `RunnablePassthrough` soruyu olduğu gibi taşır → `{"docs", "question"}`.
  - `.assign(answer=…)` bu sözlüğe cevabı ekler; dokümanlar kaybolmaz. Böylece cevaptaki kaynaklar, gerçekten getirilen chunk'larla karşılaştırılabiliyor.
  - Alternatif: LangChain'in hazır `create_retrieval_chain` yardımcısı. Kullanmadım: aynı işi gizli yapıyor, açık hali hem öğretici hem kolay değiştirilir.
- **Bağlam biçimi:** Her chunk `[kısa_ad, s.X, §Y]` etiketi altında **orijinal metniyle** (`text`, `search_text` değil; bkz. D20) veriliyor. Bölüm numarası varsa `§3.2`, yoksa adı (`§Abstract`); iki sayfalı chunk `s.2–3`.
- **Prompt kuralları:** yalnızca bağlam; her iddiadan sonra etiketi aynen kopyala; cevap yoksa yalnızca "Dokümanda bulamadım."; cevap Türkçe, alıntı ve terimler orijinal dilde. Talimat İngilizce: küçük modeller İngilizce talimatı daha tutarlı izliyor.
- **Neden "bulamadım" kuralı:** Kural olmasa model bağlamda olmayan bir soruya kendi bilgisiyle (ya da uydurarak) cevap verir; kaynaklı asistanın güvenilirliği tam olarak bu sınıra dayanıyor. Eval'deki 4 "dokümanda yok" sorusu bunu ölçüyor.
- **Kaynak kontrolü:** `check_citations` cevaptaki etiketleri bağlama verilen etiketlerle karşılaştırır; bağlamda olmayan etiket = uydurulmuş kaynak. Şimdilik CLI uyarısı; Aşama 7'de metrik olacak.
- **Bağlam boyutu:** İlk 5 chunk (~1.200 token). Hızlı eval'de Recall@5 = 0,59: bazı sorularda doğru chunk bağlama girmiyor. Reranker (Aşama 6) bunu hedefliyor.

### D27. LLM: qwen3:4b yerine qwen3:4b-instruct
- **Bulgu (Apple M4, Ollama 0.40.18):** qwen3:4b "hibrit" model: aynı ağırlıklarla "düşünen" ve "düşünmeyen" modlarda çalışabiliyor. Varsayılan modda "2+2 kaç?" için **2.892 token gizli düşünme, 88 sn**; cevap tek kelime. `/no_think` ekiyle bile 637 token, 18 sn.
- **Kapatma denemeleri** (OpenAI uyumlu API üzerinden):
  - `think: false`: yok sayıldı (2.591 token, 99 sn).
  - `reasoning_effort: "none"`: düşünme ayrı alana gitmedi, **cevabın içine** yazıldı ("Okay, so the user is asking…").
  - Sonuç: güvenilir değil; süre de soruya göre 10–99 sn arasında oynuyor.
- **Karar:** Aynı ailenin yalnızca talimat izleyen sürümü **qwen3:4b-instruct** (Qwen3-4B-Instruct-2507, 2,5 GB). Kod değişmedi; yalnızca `LLM_MODEL` ortam değişkeni (model sunucusu kuralının faydası).
- **Neden RAG için yeterli:** Burada model akıl yürütmüyor, verilen bağlamı özetleyip kaynak gösteriyor. Düşünme modu bu iş için gecikmeye değmez. "Düşünen" model ile karşılaştırma Aşama 9'daki matrise eklenebilir.

### D28. İlk uçtan uca sonuç ve "doğru sayfa ≠ doğru chunk" dersi
- **Ölçüm:** `uv run python -m eval.run --answers`. qwen3:4b-instruct (Ollama, Apple M4), e5-small, yalnızca dense, Türkçe sorgu, bağlamda 5 chunk. Sonuç dosyası: `docs/benchmarks/answers/2026-11-24_qwen3_4b_instruct.json`.

| Ölçüt | Sonuç |
|---|---|
| Doğru reddetme ("dokümanda yok" soruları) | **4/4** |
| Uydurulmuş kaynak etiketi | **0** |
| Kaynak etiketi olmayan cevap | **0** |
| Yanlış reddetme (cevaplanabilir sorular) | 6/16 |
| Soru başına süre (ortanca) | 5,9 sn |

- **Yanlış reddetmelerin nedeni aramada, modelde değil:**
  - q11, q13, q15: beklenen sayfa ilk 5 chunk'ta yok. Bağlamda cevap olmadığı için "bulamadım" demek **doğru davranış**.
  - q08, q09: beklenen sayfa bağlamda, ama **yanlış chunk**. Sayılar tablo chunk'ında (self_rag-0059, bge_m3-0049); getirilen ise aynı sayfada tabloyu anlatan paragraflar. Model sayıyı uydurmak yerine reddetti: istenen davranış.
  - q02: getirilen chunk eğitimin sonrasını anlatıyor; veri toplama yöntemi komşu chunk'ta.
- **Ders: sayfa düzeyindeki Recall iyimser.** Eval sayfa düzeyinde tanımlı (D12): aynı sayfadaki herhangi bir chunk isabet sayılıyor. Tablo ile onu anlatan paragraf aynı sayfada olduğunda metrik "buldu" diyor, model ise cevabı göremiyor. Sayfa düzeyi yine doğru seçim (chunking değişince eval seti bozulmuyor), ama yorumlanırken bu sınır bilinmeli. Olası ek ölçüt: cevabın anahtar ifadesini içeren chunk'ın getirilip getirilmediği (D21'deki kapsama kontrolünün arama versiyonu).
- **Sonraki aşamaların hedefi:** Tablo ve şekil chunk'ları birebir kelime eşleşmesiyle bulunur ("Table 2", "PopQA", "Recall@100", "Figure 1"). Bu, BM25 ve İngilizce sorgu çevirisinin (Aşama 5) tam olarak çözmesi beklenen sorun. Aynı 20 soru ile yeniden ölçülecek.
- **Gözlem:** q12'de cevap doğru ama kaynak olarak beklenen Şekil 1 (s.1) yerine s.9'daki "Ethics Consideration" paragrafı gösterildi. Etiket bağlamda var (uydurma değil), ama asıl kaynak değil. Faithfulness bunu ölçmez; kaynak doğruluğu Aşama 7'de ayrıca ele alınacak.

### D29. BM25: kendi retriever sınıfımız, birleştirme için EnsembleRetriever
- **Karar:** BM25 için `app/bm25.py` içinde kendi `BM25Retriever` sınıfımız (LangChain `BaseRetriever` arayüzü, puanlama `rank-bm25`). Sonuç listelerinin RRF ile birleştirilmesi LangChain'in `EnsembleRetriever`'ı ile (Aşama 5c).
- **Neden hazır BM25Retriever değil:** `langchain-community` paketinde; paket "sunset" (bakımı bırakılıyor) uyarısı veriyor. Ayrıca varsayılan kelime ayırıcısı `text.split()`: "BM25," ile "bm25" farklı kelime sayılıyor.
- **EnsembleRetriever ne yapar, ne yapmaz:** Kendisi arama yapmaz; verilen retriever'ların listelerini toplar, her chunk'a `ağırlık / (60 + sıra)` puanı verip toplar, aynı chunk'ı `id_key` ile tekilleştirir. BM25 retriever'ına ihtiyaç duyar; onun yerine geçmez. Retriever'ları sırayla çalıştırır ve hepsine aynı girdiyi verir (kaynak kodundan doğrulandı).
- **Kelime ayırıcı:** küçük harf; `recall@100`, `55.8`, `bge-m3` tek parça; noktalama atılır; scikit-learn'ün İngilizce stopword listesi. Kök bulma (stemming) yok, ayrıca denenebilir.
  - Stopword'ler neden şart: makale metinlerinde "what/does/how" nadir geçtiği için idf'leri yüksek (3–4) çıkıyordu ve BM25'i alakasız paragraflara yönlendiriyordu. Çıkarınca deneme sorgusunda q09'un cevap chunk'ı 48. sıradan 11.'ye çıktı.
  - Türkçe tuzak: Küçük harfe çevirme İngilizce kuralla yapılıyor (`turkish_lower` "IDF"yi "ıdf" yapardı). Ama Python `"İ".lower()` sonucu `i` + birleşik nokta (U+0307) veriyor ve kelimeyi bölüyor; bu yüzden önce `İ → i` dönüşümü yapılıyor. Testle sabitlendi.
- **BM25 formülü (rank-bm25, k1=1,5, b=0,75):** `Σ idf(w) · f·(k1+1) / (f + k1·(1 − b + b·|D|/ort_uzunluk))`, `idf = ln((N − n + 0,5)/(n + 0,5))`. k1 doygunluk (aynı kelimenin tekrarı az ödüllendirilir), b uzunluk düzeltmesi.
  - Okapi sınırı: Chunk'ların yarısından fazlasında geçen kelimenin idf'si ≤ 0. Böyle kelimeler tek başına eşleşme sağlamaz; çok küçük derlemlerde (testler) beklenmedik boş sonuç verir.
  - Puanı 0 olan chunk döndürülmüyor: dense her zaman k sonuç verir, BM25 vermemeli; yoksa RRF alakasız chunk'lara sıra puanı dağıtır.
- **İndeks:** Bellekte, başlangıçta `data/chunks.jsonl`'dan kuruluyor (469 chunk, milisaniyeler). Dense ile aynı `search_text` indeksleniyor; aynı chunk iki listede aynı `chunk_id`'yi taşıyor.
- **Alternatif: Qdrant'ın kendi hibrit araması** (fastembed `Qdrant/bm25` seyrek vektörleri + sunucu tarafında RRF). Ölçeklenme yolu bu (milyonlarca belge, kalıcı indeks). İncelenen tuzaklar:
  1. `langchain-qdrant` koleksiyonu `modifier=IDF` olmadan kuruyor: IDF'siz kelime sayımı olur, sessizce kötü sonuç verir.
  2. Hibrit mod dense ve seyrek aramaya aynı sorguyu veriyor; bizim TR/EN tasarımı için `qdrant-client` ile özel sorgu yazmak gerekir.
  3. fastembed kelime ayırıcısı `55.8`'i `55` ve `8`, `Recall@100`'ü `recal` ve `100` diye bölüyor (kök bulma ise var).

### D30. BM25'in Türkçe sorguyla ilk ölçümü: dense ile birbirini tamamlıyor
- **Ölçüm:** `uv run python -m eval.run --fast --retriever bm25`. Çeviri yok, Türkçe sorgu. Apple M4.

| Retriever | Recall@1 | Recall@5 | Recall@10 | MRR | Gecikme |
|---|---|---|---|---|---|
| dense (e5-small) | 0,375 | 0,594 | 0,750 | 0,509 | 22 ms |
| BM25 | 0,375 | 0,562 | 0,750 | 0,485 | 0,4 ms |

- **Beklenmeyen sonuç:** Türkçe sorgu İngilizce metinde BM25 ile hiç eşleşmez sanılıyordu. Eşleşiyor, çünkü sorular İngilizce terimlerle dolu: "Ragas", "Self-RAG", "PopQA", "MKQA", "M3-Embedding", "faithfulness", "QLoRA". Bunlar tam BM25'in güçlü olduğu nadir, özel kelimeler.
- **Birbirini tamamlama:** Dense'in ilk 10'da bulamadığı q01, q12, q13'ü BM25 4., 1., 1. sırada buluyor; BM25'in bulamadığı q05, q11, q15'i dense 2., 6., 9. sırada buluyor. İkisinden en az biri **16/16** soruyu ilk 10'da buluyor. RRF ile birleştirme (5c) için güçlü bir gerekçe.
  - BM25'in kaçırdıkları terimsiz, tamamen Türkçe anlatımlı sorular (q05: "sorgu ile pasajı ayırt etmek için hangi önek"; q11: "yaz tatili" örneği). Dense'in kaçırdıkları ise özel ad/şekil numarası içerenler.
- **Eval seti uyarısı:** Sorulardaki İngilizce terim yoğunluğu BM25'i kolaylaştırıyor olabilir. Gerçek kullanıcılar da yapay zekâ konularında İngilizce terim kullanıyor, ama eval seti genişletilirken (Aşama 7) terimsiz, doğal Türkçe sorular da eklenmeli. Çevirinin (5b) katkısı en çok bu tür sorularda görülmeli.

### D31. Hibrit arama (dense + BM25, RRF): ilk ölçüm
- **Kurulum:** `app/retrieval.py`. `EnsembleRetriever(retrievers=[dense, bm25], weights=[0.5, 0.5], c=60, id_key="chunk_id")`; iki listenin her biri k sonuç getiriyor, birleşik liste ilk k'ya kısaltılıyor. Retriever `.env`'den seçiliyor: `RETRIEVER=dense|bm25|hybrid`.
- **RRF örneği:** İki listede de 2. olan chunk: `0,5/62 + 0,5/62 = 0,0161`. Yalnızca bir listede 1. olan: `0,5/61 = 0,0082`. RRF **uzlaşmayı** ödüllendiriyor: iki yöntemin birlikte beğendiği chunk, tek bir yöntemin şampiyonunu geçiyor.
- **Hızlı eval (Türkçe sorgu, çeviri yok, Apple M4):**

| Retriever | Recall@1 | Recall@3 | Recall@5 | Recall@10 | MRR |
|---|---|---|---|---|---|
| dense | 0,375 | 0,531 | 0,594 | 0,750 | **0,509** |
| BM25 | 0,375 | 0,500 | 0,562 | 0,750 | 0,485 |
| hybrid | 0,375 | 0,469 | **0,625** | **0,812** | 0,487 |

- **Cevap eval (qwen3:4b-instruct, bağlamda 5 chunk):**

| | dense | hybrid |
|---|---|---|
| Doğru reddetme | 4/4 | 4/4 |
| Tam cevap (16 cevaplanabilir soru) | 10 | 9 |
| Kısmi cevap (içerik + "bulamadım") | 0 | 2 (q14, q16) |
| Reddetme | 6 | 5 |
| Geçersiz kaynak etiketi | 0 | 1 (q14: model `bge_m3` yerine `bge_m-3` yazdı) |

- **Yorum:** Hibrit, ilk 10'da daha çok doğru sayfa getiriyor (Recall@10 +0,06), ama ilk 5'te fark küçük ve cevap kalitesine yansımıyor. RRF uzlaşmayı ödüllendirdiği için yalnızca bir yöntemin bulduğu chunk'lar (q11: yalnızca dense, 6. sıra) geriye düşüyor; "ikisinden biri 16/16 buluyor" üst sınırına ulaşılamıyor.
- **Karar:** Varsayılan retriever şimdilik **dense** kalıyor (ölçülmüş bir iyileşme yok). Hibritin asıl değeri reranker ile birlikte bekleniyor (Aşama 6): reranker ilk 10–20 adayı yeniden sıralar, bu yüzden aday havuzunun genişliği (Recall@10/20) önemli; hibrit tam bunu artırıyor.
- **Ölçümde düzeltilen iki hata:**
  1. "Reddetme" sayımı, cevabın içinde "Dokümanda bulamadım." geçmesine bakıyordu. Model bazen önce kısmi cevap verip sonuna bu cümleyi ekliyor; bunlar reddetme sayılıyordu. Artık üç tür var: `answer`, `partial`, `refusal`. Kayıtlı iki sonucun özeti, LLM yeniden çalıştırılmadan saklanan cevaplardan yeniden hesaplandı.
  2. Kaynak etiketi düzeltme fonksiyonu her tireyi uzun tireye çeviriyordu (`bge_m-3` → `bge_m–3`); artık yalnızca sayfa aralıklarına uygulanıyor.
  3. (Süreç) `--answers` sonuç dosyasının adında retriever yoktu; hibrit sonuç dense sonucunun üstüne yazıldı. Dense sonuç git'ten geri alındı, dosya adına retriever eklendi.
- **Görülen model hatası (sayımların yakalamadığı):** Karşılaştırma sorularında 4B model iki makalenin bilgilerini karıştırıyor (q14: M3'ün [CLS] yöntemini E5'e; q16: QLoRA bulgularını Ragas'a mal ediyor). Etiket geçerli, iddia yanlış. Bunu RAGAS faithfulness ölçümü yakalamalı (Aşama 7); daha büyük model karşılaştırması Aşama 9.

### D32. TR→EN sorgu çevirisi ve varsayılan retriever: dense(TR) + BM25(EN)
- **Çeviri zinciri:** `app/translate.py`, LCEL ile `prompt | LLM | metin`. Ardından temizleme adımı: "Translation:" etiketi, tırnaklar ve açıklama satırları atılır. Çıktı boşsa orijinal soru kullanılır (çeviri başarısız olsa da arama çalışır).
  - **Temperature 0:** Her adımda en olası token seçilir. Aynı soru her seferinde aynı çeviriyi verir; eval tekrarlanabilir kalır.
  - **Prompt kuralları:** Teknik terimler, model/veri seti adları ve sayılar aynen kalır. "Tablo 6" → "Table 6". Zaten İngilizce olan soru değiştirilmez. Bunun için sezgisel bir "Türkçe karakter var mı" kontrolü yerine modele güveniliyor: "E5 modeli neyi ölçer" sorusunda hiç Türkçe karakter yok.
- **Eval için kayıtlı çeviriler:** `eval/translations.jsonl` (`uv run python -m eval.translations`). Hızlı eval LLM çağırmaz; her koşu aynı çevirileri kullanır, böylece Recall farkı çeviri rastlantısından değil retriever'dan gelir.
  - Alanlar: `en` modelin ham çevirisi, hiç değiştirilmez (gerçek sistemin göreceği budur); `en_fixed` insan düzeltmesi; `reviewed`.
  - Önlemler: Dosya varsa `--force` olmadan yeniden üretilmez (insan kontrolü silinmesin). Yükleyici, Türkçe soru sonradan değiştiyse "çeviri eski" diye hata verir.
  - 20 sorunun 20'si çevrildi, ortanca 0,83 sn (en fazla 1,69 sn), qwen3:4b-instruct, Apple M4.
  - Kontrol bulguları:
    - **q11 yanlış:** "deneme" → "trial" (doğrusu "essay"; "trial" Self-RAG'de 0 kez geçiyor).
    - **q07, q16:** Türkçe "uyum" → "alignment". Ragas makalesi "agreement" diyor; "alignment" 0 kez geçiyor. Bu çeviri hatası değil, **kelime uyuşmazlığı** (vocabulary mismatch): soran kişi makalenin hangi kelimeyi seçtiğini bilemez. BM25'i yapay olarak kolaylaştırmamak için düzeltilmedi.
- **Tasarım: önce çevir, sonra dağıt.** Retriever girdisi `{"tr": ..., "en": ...}` sözlüğü. Çeviri bir kez yapılır; her kol `itemgetter("tr"|"en")` ile kendi dilini alır. Varyantlar kodda bir tablo olarak tutuluyor (`BRANCHES`: varyant → (dil, motor) listesi). Aynı motor birden fazla kolda kullanılırsa bir kez kurulup paylaşılıyor.
  - `EnsembleRetriever.invoke` girdiyi `str` diye tipliyor, ama kaynak koduna göre (langchain-classic 1.1.0, `rank_fusion`) girdiyi değiştirmeden her kola iletiyor. Sözlük girdisi bu davranışa dayanıyor; bir testle sabitlendi (`test_ensemble_passes_a_dict_query_unchanged`). Yeni bir sürüm girdiyi dönüştürürse test kırılır.
  - Çevirisiz varyantlarda sorgu yalnızca `{"tr"}`; LLM boşuna çağrılmaz. Çevirili bir varyant `"en"`yi bulamazsa `KeyError` ile hata verir, sessizce Türkçe soruyla aramaz.
- **Hızlı eval** (16 cevaplanabilir soru, e5-small, kayıtlı çeviriler, Apple M4; gecikmeye çeviri dahil değil):

| Varyant | Kollar | R@1 | R@3 | R@5 | R@10 | MRR | Gecikme |
|---|---|---|---|---|---|---|---|
| dense | dense(TR) | 0,375 | 0,531 | 0,594 | 0,750 | 0,509 | 22 ms |
| bm25 | BM25(TR) | 0,375 | 0,500 | 0,562 | 0,750 | 0,485 | 0,6 ms |
| hybrid | dense(TR) + BM25(TR) | 0,375 | 0,469 | 0,625 | 0,812 | 0,487 | 21 ms |
| dense_en | dense(EN) | 0,312 | 0,562 | 0,688 | 0,844 | 0,492 | 19 ms |
| bm25_en | BM25(EN) | **0,469** | 0,656 | 0,750 | **0,906** | **0,646** | 0,5 ms |
| dense_tr_en | dense(TR) + dense(EN) | 0,438 | 0,562 | 0,656 | 0,812 | 0,552 | 43 ms |
| hybrid_en | dense(TR) + dense(EN) + BM25(EN) | 0,375 | 0,656 | 0,719 | 0,844 | 0,556 | 44 ms |
| **dense_tr_bm25_en** | dense(TR) + BM25(EN) | 0,375 | **0,719** | **0,781** | 0,844 | 0,563 | 22 ms |

  - Eski üç varyant, refactor sonrası dünküyle birebir aynı sayıları verdi: yeni yapı davranışı değiştirmedi.
- **Bulgu 1: çevirinin en büyük katkısı BM25'e.** MRR 0,485 → 0,646. İlk 10'da bulunamayan soru kalmadı. Kelime eşleşmesi makalenin dilinde sorulunca çalışıyor; CLAUDE.md'deki dil stratejisinin gerekçesi ölçümle doğrulandı.
- **Bulgu 2: yanlış tahmin.** q11'deki "trial" hatasının BM25'i bozacağını tahmin etmiştim; bm25_en q11'i 1. sırada buldu. Sorgudaki diğer kelimeler (Self-RAG, Figure 1, vacation, prompt) tek kelimelik hatayı telafi etti. BM25 tek bir kelimeye değil, kelimelerin toplamına bakar.
- **Bulgu 3: kol sayısı = oy sayısı.** hybrid_en, bm25_en'den kötü. Eşit ağırlıklı üç kolda dense fiilen 2/3 oy alıyor. q13'te BM25(EN) doğru chunk'ı 1. sırada buluyor, iki dense kol hiç bulamıyor:
  - Doğru chunk (yalnız BM25'te 1.): `1/3 · 1/61 = 0,0055`
  - İki dense listede 5. olan yanlış chunk: `2 · 1/3 · 1/65 = 0,0103`
  - Sonuç: BM25'in "eminim" sinyali bastırılıyor (D31'deki "tek listede bulunanı geriye itme" sorununun güçlü hâli). Çözüm, ağırlık denemek değil, gerekçesi önceden belli bir varyant: **her motor kendi en iyi dilinde, birer oy** (dense TR + BM25 EN). q13 hybrid_en'de bulunamıyordu, bu varyantta 5. sırada.
  - Ağırlıkları 16 soruda deneyerek ayarlamak bilinçli olarak yapılmadı: bu sorulara uyan, yenilerinde işe yaramayan bir ayar bulunurdu (aşırı uyum).
- **Cevap eval** (qwen3:4b-instruct, bağlamda 5 chunk, çeviri canlı ve gecikmeye dahil, Apple M4):

| | dense | hybrid | bm25_en | **dense_tr_bm25_en** |
|---|---|---|---|---|
| Doğru reddetme | 4/4 | 4/4 | 4/4 | 4/4 |
| Tam cevap (16) | 10 | 9 | 11 | **13** |
| Kısmi | 0 | 2 | 1 | 0 |
| Reddetme | 6 | 5 | 4 | 3 |
| Kaynak bağlamdaydı ama reddetti | — | — | 3 | 2 (q08, q09) |
| Geçersiz etiket | 0 | 1 | 0 | 0 |
| Gecikme (ortanca) | 5,9 sn | 5,6 sn | 6,5 sn | 7,8 sn |

  - dense_tr_bm25_en cevapları beklenen cevaplarla elle karşılaştırıldı:
    - **10 doğru:** q01, q03–q07, q10, q11, q13, q16. q16 dün makaleleri karıştırıyordu, şimdi doğru.
    - **1 eksik:** q02.
    - **2 yanlış:** q12 (üç "Multi"den biri yanlış), q14 (E5'in average pooling'ini söylemiyor). Bunlar model hatası, arama hatası değil.
  - Bu elle kontrol yalnızca bu varyant için yapıldı; dünkü dense cevapları aynı titizlikle okunmadı. Otomatik doğruluk ölçümü Aşama 7'de (RAGAS).
- **Karar:** Varsayılan `RETRIEVER=dense_tr_bm25_en`. İlk 5'te en iyi Recall (0,781) bu varyantta; LLM'e 5 chunk verildiği için en önemli metrik bu. Cevap sayısı da aynı yönü gösteriyor (10 → 13).
  - **Bedeli:** Soru başına ~1,9 sn daha uzun. ~0,8 sn'si çeviriden, gerisi daha çok soruya (daha uzun) cevap verilmesinden geliyor.
  - **Sınırlar:**
    - 16 soru az; farkların çoğu 1–2 soruluk.
    - Eval seti İngilizce terim ağırlıklı ve bu BM25'i kolaylaştırıyor (D30).
    - Anlam sorularında (q05, q15) dense hâlâ daha iyi; bu yüzden dense kol tutuluyor.
  - Aşama 7'de eval seti 40–60 soruya çıkınca yeniden ölçülecek. Reranker (Aşama 6) bu varyantın aday listesi üzerine kurulacak.
- **Süreç düzeltmesi:** Aynı gün aynı varyant iki kez çalıştırılınca sonuç dosyası üzerine yazılıyordu. Artık `unique_path` dosya varsa `_2`, `_3` ekliyor (CLAUDE.md: eski sonuç asla ezilmez).

### D33. Reranker (cross-encoder): arama ölçümleri iyileşti, cevaplar iyileşmedi; varsayılan kapalı
- **Bi-encoder ile cross-encoder farkı:**
  - **Bi-encoder** (dense arama, e5): Soru ve chunk ayrı ayrı vektöre çevrilir. Chunk vektörleri ingest'te bir kez hesaplanır; arama hızlıdır, ama iki metin birbirini hiç "görmez", bütün anlam tek bir vektöre sıkışır.
  - **Cross-encoder:** Soru ve chunk transformer'a birlikte girer (`[soru] [SEP] [chunk]`). Dikkat (attention) katmanları sorudaki her kelimeyi chunk'taki her kelimeyle karşılaştırır, model tek bir alaka puanı verir. Daha isabetlidir, ama önceden hesaplanacak bir şey yoktur: her (soru, chunk) çifti için model baştan çalışır.
- **Neden iki aşama:** 469 chunk'ın hepsini cross-encoder'dan geçirmek, soru başına 469 model çalıştırması demek. Bu yüzden önce hızlı arama 20 aday getirir (önemli olan Recall: doğru chunk 20'nin içinde mi?), sonra cross-encoder yalnızca bu 20 adayı sıralar (önemli olan doğru chunk'ın ilk k'ya girmesi).
- **LangChain'de ne kullanıldı** (langchain-classic kaynak kodundan kontrol edildi):
  - `CrossEncoderReranker`: Her aday için `(soru, page_content)` çifti kurar, `model.score(çiftler)` ile puanlatır, büyükten küçüğe sıralar ve ilk `top_n`'i döndürür. Kullanıldı.
  - Model sarmalayıcısı `HuggingFaceCrossEncoder` yalnızca `langchain-community`'de var (kullanılmıyor, D29). Bu yüzden `langchain_core.cross_encoders.BaseCrossEncoder` arayüzüyle kendi sarmalayıcımız yazıldı (`app/rerank.py`, içinde sentence-transformers `CrossEncoder`).
  - `ContextualCompressionRetriever` kullanılmadı: aynı sorguyu hem retriever'a hem reranker'a veriyor. Bizim sorgumuz `{"tr","en"}` sözlüğü, reranker'a ise tek bir dilde metin gerekiyor. Yerine 3 satırlık LCEL: adayları getir, `query[dil]` ile yeniden sırala.
  - Puanlar sigmoid'den geçmiş ya da ham logit olabilir; sıralama değişmez, çünkü sigmoid tekdüze (monoton) artan bir fonksiyon.
- **Karşılaştırılan iki reranker** (bilgiler Hugging Face'ten):
  - `bge_m3`: `BAAI/bge-reranker-v2-m3`, Türkçe soruyla. 568M parametre, çok dilli, Apache-2.0, ~2,3 GB.
  - `minilm_en`: `cross-encoder/ms-marco-MiniLM-L6-v2`, İngilizce çeviriyle. 23M parametre, yalnızca İngilizce, Apache-2.0, ~90 MB.
  - Bu karşılaştırmanın sorduğu soru: "Çeviri varken büyük, çok dilli bir reranker'a gerek var mı?"
- **Sessiz kesme bulundu ve düzeltildi:**
  - MiniLM'in azami uzunluğu 512 token. En uzun soruyla birlikte **142 tablo chunk'ının 94'ü** bu sınırı aşıyordu (en uzun çift 1538 token); model tabloların alt satırlarını hiç görmeden puanlayacaktı.
  - Neden: Docling'in hizalı Markdown tabloları (`|----------|`). BERT'in WordPiece tokenizer'ı her tireyi ayrı bir token sayıyor; e5'in SentencePiece tokenizer'ı tire dizisini birleştiriyor. Chunk boyutunu e5'e göre ayarlamıştık (D24); **token sınırı modele özgüdür.**
  - Çözüm: Yalnızca reranker girdisinde tablo dolgusu sıkıştırılıyor (`compact`: 3'ten uzun tire dizisi → `---`, çoklu boşluk → tek boşluk). İndekse dokunulmadı. Sonrasında sınırı aşan çift sayısı MiniLM'de 94'ten 0'a, bge'de 4'ten 0'a indi (bge'nin sınırı 8192 olduğu için onda zaten kesme yoktu).
  - Sarmalayıcı sınırı aşan çiftleri sayıyor; sayı eval sonuç dosyasına yazılıyor (`reranker_counts`). Bu koşularda 340 çiftin 0'ı.
- **Hızlı eval** (16 cevaplanabilir soru, retriever `dense_tr_bm25_en`, 20 aday → ilk 10, Apple M4; bge MPS üzerinde float32):

| Reranker | R@1 | R@3 | R@5 | R@10 | MRR | Gecikme (çeviri hariç) |
|---|---|---|---|---|---|---|
| yok | 0,375 | 0,719 | 0,781 | 0,844 | 0,563 | 22 ms |
| bge_m3 (TR) | **0,562** | 0,656 | **0,812** | 0,906 | 0,670 | 2695 ms |
| minilm_en (EN) | 0,531 | **0,781** | 0,781 | 0,906 | **0,706** | 140 ms |

  - Her iki reranker da q01'i kurtardı: q01 reranker'sız ilk 10'da yoktu ama 20 adayın içindeydi.
  - Güçlü yanları farklı: bge şekil sorularının üçünü de 1. sıraya koydu; minilm tek sayfalık sorularda R@3 = 1,00 yaptı.
  - Reranker her zaman iyileştirmiyor: bge q05'i 2. sıradan 9.'ya, minilm q12'yi 3.'den 6.'ya düşürdü.
- **Cevap eval** (qwen3:4b-instruct, bağlamda 5 chunk, çeviri canlı; aynı gün, Apple M4):

| | reranker yok | bge_m3 | minilm_en |
|---|---|---|---|
| Doğru reddetme | 4/4 | 4/4 | 4/4 |
| Cevaplanan / kısmi / reddedilen (16) | 13 / 0 / 3 | 10 / 2 / 4 | 12 / 0 / 4 |
| **Doğru** (elle, beklenen cevapla) | **10** | **10** | **7** |
| Gecikme (ortanca) | 8,2 sn | 12,3 sn | 9,8 sn |

  - **Tekrarlanabilirlik kontrolü:** Reranker'sız koşu bugün yeniden çalıştırıldı; 20 cevabın 20'si dünküyle birebir aynı (temperature 0). Gecikme 7,8 sn'den 8,2 sn'ye çıktı; karşılaştırma aynı günün sayısıyla yapıldı.
  - Doğruluk elle sayıldı, tek koşu. Sayılara q02 (yüzeysel) ve minilm'in q16'sı (belirsiz) dahil değil. Kısmi cevaplar içerik doğruysa doğru sayıldı (bge q16).
  - **Kazanılanlar:** bge q12'yi düzeltti (baseline'da üç "Multi"den biri yanlıştı) ve q02'ye daha ayrıntılı cevap verdi.
  - **Kaybedilenler:**
    - q05 (bge): Doğru chunk ilk 5'ten düştü; model reddetti. Bağlamda kaynak olmadığı için davranış doğru, hata reranker'ın.
    - q12 (minilm): Aynı durum; Şekil 1 chunk'ı ilk 5'ten düştü.
    - q11 (ikisinde de): Kaynak bağlamda, ama reranker'ın öne çıkardığı "retrieval nasıl çalışır" chunk'ları modeli yanılttı. Model "retrieval yapmıyor" yerine arama sürecini anlattı.
    - q10 (minilm): Yanlış sayı (%87,0 yerine %64,4); bağlama giren başka bir tablo satırından.
  - **Gecikme:** minilm +1,6 sn, bge +4,1 sn. Bunun 0,14 ve 2,7 sn'si reranking'in kendisi. Kalan ~1,4 sn'nin nedeni ölçülmedi; bağlamlar ~%10 uzadı (ortanca 4168 → ~4570 karakter), reranker ile Ollama aynı GPU belleğini paylaşıyor olabilir.
- **Neden arama iyileşti ama cevaplar iyileşmedi:**
  1. LLM'e 5 chunk gidiyor; R@5 neredeyse hiç değişmedi (minilm 0,781 → 0,781). Reranker ilk 5'in **içindeki sırayı** değiştirdi; LLM için sıra pek önemli değil.
  2. Ölçüt sayfa düzeyinde (D28): Aynı sayfanın yanlış chunk'ı da isabet sayılıyor. Reranker'ın "konuyla ilgili ama cevabı içermeyen" chunk'ları öne çıkarması Recall'da görünmüyor, cevapta görünüyor (q11).
  3. 4B model dikkat dağıtıcı chunk'lara karşı hassas: Bağlamdaki her chunk "alakalı görünür" hâle gelince yanlış olanı seçebiliyor.
  4. Karşılaştırma soruları (q14–q16, R@5 0,17–0,33) bir sıralama sorunu değil, çeşitlilik sorunu: Cross-encoder her chunk'ı tek tek puanlar, ilk 5 tek makaleden gelebilir. → G1 (LangGraph) belge karşılaştırma aracı.
- **Karar:** Varsayılan **`RERANKER=` (kapalı)**. Ölçülmüş bir cevap kazancı yok; minilm doğruluğu düşürdü, bge 4 sn ekliyor. Kod ve iki reranker seçeneği kalıyor (`RERANKER=bge_m3|minilm_en`).
  - İki reranker arasında bge daha güvenli: doğrulukta baseline ile berabere, minilm'den 3 doğru fazla. Ama 19 kat yavaş.
  - **Sınırlar:** 16 soru, elle doğruluk, tek koşu; farkların çoğu 1–3 soru.
  - **Yeniden ölçülecek:**
    - Aşama 7: 40–60 soru, RAGAS faithfulness ve chunk düzeyinde bir alaka ölçütü.
    - Aşama 9: daha büyük LLM. Daha güçlü bir model, daha iyi sıralanmış bağlamdan daha çok yararlanabilir.
  - **Denenmemiş fikirler:**
    - Reranker + **3 chunk'lık bağlam** (minilm R@3 0,781 > baseline 0,719): Daha kısa prompt, daha hızlı ve daha az dikkat dağıtan bir cevap üretebilir.
    - bge'yi float16 ile çalıştırmak (gecikme).

### D34. Derlem 5 → 18 makale: aday seçimi, iki ingest düzeltmesi ve gerileme ölçümü
- **Neden önce derlem:** 5 makalede doğru chunk'ı bulmak kolaydı ve skorlar iyimser çıkıyordu. Ayrıca eval soruları yazıldıktan sonra makale eklenirse "dokümanda yok" soruları cevaplanabilir hâle gelebilirdi. Bu yüzden derlem, eval seti büyütülmeden önce büyütüldü.
- **Aday seçimi:**
  - Projenin kullandığı ya da kullanacağı tekniklerden 33 aday belirlendi; lisanslar arXiv OAI-PMH'tan kontrol edildi.
  - **13'ü CC BY 4.0:** ARES, ColBERTv2, Contriever, Multilingual E5, RAPTOR, GraphRAG, Chain-of-Thought, Self-Consistency, ReAct, Reflexion, Mistral 7B, vLLM, Docling.
  - Elenenler:
    - LoRA, DPR, HyDE, Lost in the Middle, Llama 2, MTEB ve diğerleri: arXiv varsayılan lisansı.
    - BEIR, Sentence-BERT: CC BY-SA.
    - SPLADE: CC BY-NC-SA.
  - Seçim ölçütü, eşleştirilebilir konular. Ragas ↔ ARES, E5 ↔ mE5 ↔ bge-m3 ↔ Contriever ↔ ColBERTv2, CoT ↔ Self-Consistency, ReAct ↔ Reflexion, RAPTOR ↔ GraphRAG çiftleri karşılaştırma soruları için doğal; aynı zamanda arama için gerçekçi dikkat dağıtıcılar.
  - Sürümler arXiv API'den alınıp sabitlendi (eval sayfa numaraları PDF sürümüne bağlı).
- **Sonuç:** 18 makale, 1734 chunk (metin 1103, tablo 412, şekil 219). Docling ile ayrıştırma 13 makalede 2 dk 25 sn; e5-small ile indeksleme 25 sn (Apple M4).
- **Düzeltme 1: yazar adları bölüm başlığı sanılıyordu.**
  - Docling, ilk sayfadaki yazar adlarını "section header" olarak etiketledi. ARES'te "Matei Zaharia" Giriş bölümünün ortasında başlık oldu ve sonraki 8 paragraf `§Matei Zaharia` diye kaynak gösterilecekti. Aynı durum Reflexion'da (5 yazar adı) ve Docling'de ("Version 1.0") da vardı.
  - Kural (`demote_front_matter_headings`): 1. sayfada numarasız bir başlık, yalnızca belgenin başlığıysa (ilk başlık), "Abstract" ya da "Introduction" ise bölüm başlangıcı sayılır; diğerleri düz metne çevrilir ve bölümler yeniden hesaplanır.
  - 8 başlık metne çevrildi (3 makale). Eski 5 makalede hiçbir eleman değişmedi. Docling'e bağlı olmayan saf bir fonksiyon olduğu için CI'da test ediliyor. `ingest.parse` çevrilen başlık sayısını yazdırıyor.
- **Düzeltme 2: uzun tablo altyazıları her parçada tekrarlanıyordu.**
  - Token sayacı (D24) 24 chunk'ın 512 sınırını aştığını yakaladı (en uzunu 787). Hepsi ARES tablolarından. Altyazılar bir paragraf uzunluğunda (Tablo 1'de 356 token); `split_table` altyazıyı ve başlık satırını her parçaya tekrar koyduğu için tek satırlık parçalar bile ~770 token'a çıkıyordu.
  - Kural: Altyazı bütçenin yarısını (200 token) aşıyorsa tam altyazı **bir kez** ayrı parça olarak indekslenir; satır parçalarına yalnızca başlığı konur ("Table 1: ARES Ranking ... GPT-3.5 Judge"). "vs." kısaltması yüzünden ilk noktadan değil, ikinci iki noktadan kesiliyor.
  - Eşik bilerek yüksek seçildi; yalnızca ARES'in 4 tablosu etkileniyor. Self-RAG Tablo 2 (145 token, bilinen "neredeyse kopya parçalar" sorunu) etkilenmiyor. Böylece eski 5 makalenin 469 chunk'ı **birebir aynı** kaldı (kontrol edildi) ve gerileme ölçümü yalnızca derlem büyümesini ölçüyor.
  - **Kalan 4 chunk kabul edildi:** ARES Tablo 6 çok geniş; sütun başlığı satırı tek başına 332 token, `|---|` ayırıcısı 90 token. Bu 4 chunk'ta (%0,2) indeksteki son ~35 token kesiliyor; LLM'e giden metin tam. Ayırıcıları bütün tablolarda sıkıştırmak bunu çözer, ama eski chunk'ları da değiştirir; ayrı bir ölçümle yapılmalı.
- **Gerileme ölçümü** (aynı 20 soru; `dense_tr_bm25_en`; e5-small; qwen3:4b-instruct; Apple M4):

| Varyant | R@1 | R@3 | R@5 | R@10 | MRR |
|---|---|---|---|---|---|
| dense | 0,375 → 0,375 | 0,531 → 0,469 | 0,594 → 0,469 | 0,750 → 0,750 | 0,509 → 0,481 |
| bm25_en | 0,469 → 0,594 | 0,656 → 0,719 | 0,750 → 0,750 | 0,906 → 0,750 | 0,646 → 0,693 |
| hybrid_en | 0,375 → 0,375 | 0,656 → 0,656 | 0,719 → 0,656 | 0,844 → 0,812 | 0,556 → 0,537 |
| **dense_tr_bm25_en** | 0,375 → 0,375 | 0,719 → 0,594 | 0,781 → 0,688 | 0,844 → 0,781 | 0,563 → 0,521 |

| Cevap eval | 5 makale | 18 makale |
|---|---|---|
| Doğru reddetme | 4/4 | 4/4 |
| Cevaplanan / kısmi / reddedilen (16) | 13 / 0 / 3 | 10 / 1 / 5 |
| Doğru (elle) | 10 | 9 |
| Gecikme (ortanca) | 8,2 sn | 7,3 sn |

- **Yorum:**
  - **Gerileme beklenen yönde ve büyüklükte:** Varsayılan varyantta R@5 −0,09 (16 soruda ~1,5 soru). 5 makalelik sonuçlar iyimsermiş; derlemi büyütmenin amacı bunu görmekti.
  - **Kardeş makale etkisi (q05):** mE5 de "query:/passage:" öneklerini anlatıyor. Onun chunk'ları E5'in 4. sayfasını bağlamdan itti; soru E5'i sorduğu için model doğru şekilde reddetti. Yeni eval soruları bu etkiyi bilinçli olarak ölçmeli (kardeş çiftler).
  - **"Yok" soruları hâlâ geçerli:** q19'da bağlama mE5 chunk'ları, q18'de Mistral'in lisans chunk'ı girdi; model ikisinde de doğru şekilde reddetti.
  - **bm25_en'nin R@1'i arttı** (0,469 → 0,594). Olası açıklama, idf'in derleme bağlı olması: kelimelerin ayırt ediciliği değişti. Bu bir tahmin, ölçülmedi.
  - **Varyant kararı (D32) değişmedi:** 16 soruda farklar hâlâ birkaç soruluk; yeniden karar 40–60 soruluk eval setiyle verilecek.

### D35. Eval sorularının doğrulanması: elle değil, kanıtla
- **Durum:** İlk 20 soru elle, PDF'e bakılarak doğrulandı. Set 40–60 soruya büyürken kalan soruları elle kontrol etmek istemedim. Ama taslakları Claude yazıyor; hiç kontrol edilmezse eval, onun hatalarını "doğru cevap" diye kabul eder. Sistem doğru cevap verse bile yanlış sayılabilir.
- **Değerlendirilen seçenekler:**
  1. **Otomatik kanıt kontrolü.** Seçildi.
  2. Kanıt kontrolü + her partide rastgele 1 sorunun elle kontrolü (örnekleme).
  3. İkinci bir LLM'e kontrol ettirmek. Elendi: yerelde çalışabilecek modeller taslağı yazandan daha güvenilir bir hakem değil; ayrıca RAGAS hakemiyle iç içe geçer.
- **Nasıl çalışıyor:**
  - Elle doğrulanmamış (`verified: false`) her cevaplanabilir soru, **her kaynak sayfası için** o sayfanın ayrıştırılmış metninden birebir kopyalanmış bir alıntı taşır (`evidence`: paper, page, quote; en az 20 karakter).
  - "Dokümanda yok" soruları, adı geçen belgede **hiç geçmemesi gereken** kelimeleri taşır (`absent_terms`).
  - Şema bunu yükleme sırasında zorunlu kılıyor: Kanıtı olmayan doğrulanmamış bir soru yüklenemez, sessizce eval'e giremez.
  - `eval/check_evidence.py` alıntıları sayfalarda, yok kelimelerini belgelerde arar. Büyük/küçük harf ve boşluk farkı yok sayılır; "İ" önce "i"ye çevrilir (Python'un `lower()` sorunu, D29).
- **Neden Docling'in metniyle karşılaştırılıyor:** Alıntılar PDF'in kendisiyle değil, sistemin gördüğü ayrıştırılmış metinle karşılaştırılıyor. Docling'in yanlış okuduğu bir kelime alıntıda da aynı yanlışla geçer; eval sistemin gerçekte erişebildiği bilgiyi ölçmeli.
- **Kontrolün kendisi test edildi:** Gerçek veride q21'in sayfası bilerek 2'den 3'e çevrildiğinde eksik alıntı raporlandı; q30'a makalede geçen bir kelime ("sliding window") eklendiğinde de yakalandı. Hiç başarısız olmayan bir kontrol, çalıştığını kanıtlamaz.
- **Yakaladıkları:** Yanlış sayfa, yanlış belge, uydurulmuş ya da yanlış hatırlanmış alıntı, aslında cevaplanabilir olan "yok" sorusu.
- **Yakalayamadıkları:**
  - Doğru bir alıntıdan yanlış bir cevap çıkarılması (ör. q24 ve q25'teki çıkarma işlemleri).
  - Belirsiz yazılmış sorular.
  - Bu, elle doğrulamaya göre daha zayıf bir güvence; sonuç dosyalarına yazılıyor (`verified_by_human`, `verified_by_evidence`).
- **Sınır:** Kontrol `data/parsed/` gerektirdiği için CI'da çalışmıyor (PDF'ler git'te yok, D9). CI yalnızca şemayı, yani kanıtın var olduğunu doğruluyor; alıntıların sayfalarda gerçekten geçtiğini yerel kontrol doğruluyor.
- **Çeviriler:** Yeni soruların çevirileri elle kontrol edilmedi (`reviewed: false`). Ölçüm zaten ham çeviriyle yapılıyor (D32). Bilinen iki çeviri hatası:
  - q26: "ilk şekil" çevrilmemiş.
  - q30: cümle anlam olarak bozuk.
  - q32: karşılaştırmanın yönü ters çevrilmiş (pypdfium ↔ Docling'in kendi arka ucu).
  - q37: "yer kaplama" (space footprint) yerine "poor coverage" yazılmış.
  - **q42: çeviri yerine uydurma.** Model soruyu çevirmedi; olmayan bir cevap yazdı: "ARES evaluates a RAG system by measuring three things: Recall@100, Precision@100, and Retrieval Quality." Dense kol Türkçe soruyla çalıştığı için doğru sayfa yine 2. sırada geldi (D32'deki "Türkçe kol sigorta" gerekçesi), ama BM25'e makalede olmayan terimler gitti. Guardrail adayı (G2): Çeviri soru biçiminde mi, uzunluğu orijinale yakın mı?
- **Son durum (7b):** 49 soru.
  - Türlere göre: 15 tek sayfa, 10 tablo, 8 şekil, 8 karşılaştırma, 8 yok.
  - İfade biçimine göre: 22 term, 15 paraphrase, 12 inference.
  - Doğrulama: 20'si elle, 29'u kanıtla; kanıt kontrolü 0 hata.
  - Hızlı eval (`dense_tr_bm25_en`, e5-small, 18 makale, 41 cevaplanabilir soru):

    | | n | R@5 | MRR |
    |---|---|---|---|
    | Tümü | 41 | 0,671 | 0,491 |
    | `term` | 16 | 0,750 | 0,524 |
    | `paraphrase` | 14 | 0,607 | 0,375 |
    | `inference` | 11 | 0,636 | 0,591 |
    | Şekil | 8 | 0,500 | 0,192 (R@1 = 0) |
    | Tablo | 10 | 1,000 | 0,853 |
    | Karşılaştırma | 8 | 0,438 | 0,455 |
- **Etiket düzeltmesi:** `eval.check_phrasing` q34 için "value, vectors" uyarısı verdi. Haklıydı: "anahtar ve değer vektörleri" makalenin kendi terimi; etiket `paraphrase`'den `term`'e çevrildi. Sıradan kelimelerden kaynaklanan uyarılar (q21 "store", q22 "limit", q37 "vectors", q38 "stage") bilerek bırakıldı. Eşik, uyarı çıkmasın diye ayarlanmadı.

### D36. 49 soruluk cevap eval'i (baseline): tablolarda iki farklı hata
- **Kurulum:** `dense_tr_bm25_en`, e5-small, 18 makale, reranker yok, qwen3:4b-instruct, bağlamda 5 chunk, Apple M4.
- **Otomatik sayımlar:**
  - Doğru reddetme: **8/8**. Tuzak sorular dahil: q30 Mistral'in eğitim verisi, q40 Self-Consistency'de GPT-4, q48 vLLM'in Apple'da çalışması, q49 GraphRAG'in RAPTOR'la karşılaştırılması.
  - 41 cevaplanabilir sorudan: 30 cevap, 2 kısmi, 9 ret.
  - Gecikme (ortanca): 8,5 sn.
  - "Uydurma etiket" uyarısı 2 soruda (q26, q47); q47'de yalnızca bölüm numarası farklı (§4.2 yerine §4).
- **Tekrarlanabilirlik:** q01–q20'nin 20 cevabı, aynı derlemdeki önceki koşuyla birebir aynı.
- **Doğruluk** (elle, beklenen cevapla karşılaştırarak, tek koşu): **24/41** (%59).
  - Eski 16 soru: 9 doğru.
  - Yeni 25 soru: 15 doğru.
    - Doğru: q22, q23, q24, q27, q28, q29, q34, q35, q36, q37, q38, q41, q42, q43, q47.
    - Yanlış ya da reddedilen: q21, q25, q26, q31, q32, q33, q39, q44, q45, q46.
  - Kardeş makale testleri geçti: q38'de mE5'in 1 milyar çifti doğru, E5'in CCPairs'i ile karışmadı; q42'de ARES'in üç ölçütü doğru, Ragas ile karışmadı.
- **Türlere göre doğru cevap:**

| Tür | Doğru | Arama R@5 |
|---|---|---|
| Tablo | **2/10** | **1,000** |
| Şekil | 6/8 | 0,500 |

  - Tablolarda arama "her şeyi buluyor" ama cevaplar en kötü. Şekillerde arama en zayıf ama cevaplar iyi: Şekli anlatan metin paragrafları çoğu zaman yetiyor (q27, q35).
- **Tablo hatalarının iki nedeni** (6 yeni tablo sorusu, kanıt alıntılarının bağlamda olup olmadığına bakılarak):
  - **A) Chunk düzeyinde arama (3 soru: q25, q31, q44).** Doğru sayfa bağlamda, ama gereken satırlar yok. Tablo satır gruplarına bölünüyor; q25'te Mistral'in satırı bağlamda, karşılaştırılacak Llama 2 13B satırı başka bir parçada kalmış. Sayfa düzeyindeki Recall bunu isabet sayıyor; D28'deki "doğru sayfa ≠ doğru chunk" uyarısının ölçülmüş hâli.
  - **B) LLM'in tablo okuması (3 soru: q32, q33, q45).** Gereken satırlar bağlamda, ama model reddediyor (q32, q45) ya da yanlış satırı okuyor (q33: BM25 satırı yerine SBERT satırı).
- **Sonuçlar:**
  1. **Kanıt alıntıları chunk düzeyinde bir ölçüt sağlıyor.** Elle doğrulanmamış her soruda, cevabı içeren cümleler biliniyor. "Getirilen chunk'lar kanıt alıntılarının ne kadarını içeriyor?" (evidence recall) LLM'siz, hızlı eval'e eklenebilir. Bu, D28'den beri açık olan "chunk düzeyinde ölçüt" sorusunun cevabı.
  2. **A için çözüm adayları:** Tablo parçalarına başlık satırı zaten tekrarlanıyor. Bir parça gelince aynı tablonun komşu parçalarını da bağlama eklemek ("parent document" fikri) ya da küçük tabloları hiç bölmemek denenebilir.
  3. **B için çözüm adayları:** Daha büyük model (Aşama 9) ya da tabloyu satır satır "anahtar: değer" metnine çevirmek. Ayrıca G1'deki tablo okuma aracı.
  4. Hepsi ölçülerek denenmeli; önce ölçüt (1).

### D37. Chunk düzeyinde ölçüt (evidence recall) ve hızlı eval ile cevap zinciri arasındaki fark
- **Ölçüt:** Kanıt alıntısı olan 25 cevaplanabilir soruda iki ölçüt:
  - `evidence_recall@k`: Sorunun kanıt alıntılarından kaçı ilk k chunk'ın metninde geçiyor?
  - `evidence_complete@k`: Hepsi birlikte geçiyor mu?
  - İkincisi karşılaştırma ve iki satırlık tablo soruları için gerekli; tek parça cevap için yetmez.
  - LLM'siz; hızlı eval'e eklendi. Cevap eval'inde her soruya `evidence_in_context` yazılıyor.
- **Ölçütün güvenilirliği:** Bir alıntı iki chunk'a bölünmüşse hiçbir zaman bulunamaz. `eval.check_evidence` bunu sayıyor: 0 alıntı bölünmüş.
- **Sonuç** (`dense_tr_bm25_en`, e5-small, 18 makale, k=5):

| | Sayfa R@5 (41 soru) | Evidence recall@5 (25) | Evidence complete@5 |
|---|---|---|---|
| Tümü | 0,671 | 0,540 | 0,400 |
| Tek sayfa | 0,667 | 0,389 | 0,333 |
| Tablo | 1,000 | 0,917 | 0,833 |
| Şekil | 0,500 | 0,400 | 0,400 |
| Karşılaştırma | 0,438 | 0,500 | **0,000** |

  - İki ölçüt farklı soru kümelerinde hesaplanıyor; doğrudan karşılaştırma yaklaşık.
  - Tek sayfa sorularında doğru sayfa %67, cevabı içeren cümle %39 geliyor.
  - Karşılaştırma sorularının hiçbirinde iki makalenin kanıtı birlikte ilk 5'e girmiyor (çeşitlilik sorunu, D33).
- **Varyant karşılaştırması** (evidence recall@5 / complete@5):

| Varyant | Recall@5 | Complete@5 | Not |
|---|---|---|---|
| `dense_tr_bm25_en` | 0,540 | 0,400 | |
| `dense` | 0,407 | 0,240 | Şekillerde 0 |
| `bm25_en` | 0,353 | 0,280 | |

  - Hibritin üstünlüğü chunk düzeyinde de geçerli.
- **Bulunan ölçüm tutarsızlığı:**
  - Hızlı eval retriever'ı k=10 ile kuruyor (her kol 10 sonuç, RRF, sonra ilk 5'e bakılıyor). Cevap zinciri ise k=5 ile (her kol 5 sonuç).
  - RRF puanı bir chunk'ın diğer listede de olup olmamasına bağlı; bu yüzden iki kurulumun "ilk 5"i farklı.
  - Örnek: q31'in ve q44'ün gereken satırları hızlı eval'de ilk 5'te (1/1, 3/3), cevap eval'inde LLM'in bağlamında yoktu (D36).
  - Yani şimdiye kadarki R@5 değerleri, LLM'e giden 5 chunk'ı tam olarak ölçmüyordu. (Tek motorlu varyantlarda fark yok; ilk 5 aynı.)
- **Önerilen düzeltme (ölçülecek):** Kol derinliğini k'dan ayırmak (ör. her kol 20 sonuç, birleştirmeden sonra k). Hızlı eval ile cevap zinciri aynı derinliği kullanır, ölçülen ile LLM'in gördüğü aynı olur. Derin listelerde RRF'nin uzlaşma sinyali de daha güçlü.

### D38. Kol derinliği 20: LLM'e giden kanıt arttı, doğru cevap sayısı değişmedi
- **Değişiklik:** `RETRIEVAL_DEPTH` (varsayılan 20). Her kol 20 sonuç getiriyor, RRF birleştiriyor, sonuç k'ya kesiliyor. Reranker açıkken derinlik en az aday sayısı kadar.
  - Tek kollu varyantlarda sonuç değişmiyor.
  - Çok kollu varyantların sonuç dosyası adında `_depth20` var.
- **Neden:** Hızlı eval (k=10) ile cevap zinciri (k=5) farklı "ilk 5" görüyordu (D37). Artık ikisi de aynı derinliği kullanıyor; hızlı eval LLM'in gördüğü bağlamı ölçüyor.
- **Açıklamanın doğrulanması:** Cevap zincirinin eski kurulumu (k=5, derinlik 5) yeniden çalıştırıldı. q31 ve q44'ün satırları bağlamda yok; D36'daki cevap eval'iyle birebir aynı.
- **Hızlı eval** (`dense_tr_bm25_en`, k=10, 41 cevaplanabilir / 25 kanıtlı soru):

| Derinlik | Sayfa R@5 | R@10 | MRR | Evidence recall@5 | Evidence complete@5 |
|---|---|---|---|---|---|
| 10 | 0,671 | 0,768 | 0,491 | 0,540 | 0,400 |
| **20** | 0,768 | 0,866 | 0,509 | **0,587** | **0,440** |
| 50 | 0,780 | 0,878 | 0,520 | 0,533 | 0,360 |

  - Derinlik 20 ölçümden önce seçilmişti. 50 sayfa düzeyinde biraz daha iyi, ama chunk düzeyinde kötü: daha derin listeler daha çok gürültü de getiriyor.
  - Hızlı eval k=10 kullandığı için "derinlik 5" ölçülemedi (`max(depth, k)`); bu karşılaştırma doğrudan cevap zinciriyle yapıldı.
- **Cevap eval** (qwen3:4b-instruct, bağlamda 5 chunk, Apple M4):

| | Derinlik 5 (D36) | Derinlik 20 |
|---|---|---|
| LLM bağlamında kanıt: recall / complete | 0,447 / 0,280 | **0,587 / 0,440** |
| Doğru reddetme | 8/8 | 8/8 |
| Doğru cevap (elle) | 24/41 | **24/41** |
| Gecikme (ortanca) | 8,5 sn | 10,1 sn |

  - Değişen sorular:
    - Kazanılan: q02, q46.
    - Kaybedilen: q11, q13 (reddediyor; q13'te kaynak bağlamdan düştü).
  - 49 cevabın 29'u değişti; 20'si aynı.
  - Gecikme artışının nedeni ölçülmedi (bağlam yine 5 chunk).
- **Sonuç: darboğaz artık LLM'in okuması.**
  - q44: Gereken 3 satırın üçü de bağlamda, model yine "ReAct daha iyi" diyor (27,4 < 29,4).
  - q33: İki satır da bağlamda, model yine SBERT satırını okuyor.
  - Arama tarafındaki iyileştirmeler 4B modelle cevaba yansımıyor. Daha büyük model (Aşama 9) ya da tabloları satır satır metne çevirmek (D36) ölçülecek.
- **Karar:** Derinlik 20 kalıyor. Gerekçeler:
  1. Ölçüm doğruluğu: hızlı eval ile LLM'in bağlamı aynı.
  2. Chunk düzeyinde gerçek kazanç.
  3. Cevaplarda kayıp yok.
- **Yan gözlem:** q01'in cevabında Çince bir kelime var ("检索" = retrieval). Qwen modeli zaman zaman Çince token sızdırıyor.

### D39. Tam eval: RAGAS + yerel hakem (gemma3:12b); faithfulness doğruluk değildir
- **Hakem seçimi:** `gemma3:12b` (Ollama, 4-bit, 8,2 GB), temperature 0.
  - Gerekçeler:
    - Bilgisayarın 16 GB belleğine sığıyor.
    - Çok dilli: Türkçe cevapları İngilizce bağlamla karşılaştırabiliyor.
    - Cevap modelinden (Qwen) farklı aileden: LLM hakemlerin kendi ailesinin çıktısını kayırma eğilimi (self-preference bias) var.
    - "Thinking" modu yok (D27).
  - Elenenler: qwen2.5:14b (aynı aile), phi4 (ağırlıkla İngilizce), mistral-nemo.
  - Adaylar ve boyutlar Ollama model sayfalarından kontrol edildi.
- **RAGAS paketi:** 0.4.4, ayrı bir `eval` bağımlılık grubunda (CI ve uygulama kurmuyor). Tam eval `uv run --group eval python -m eval.full <cevap dosyası>`.
  - **Bağımlılık bedeli 1:** RAGAS `langchain-community`'ye bağımlı. Bizim kodumuz onu import etmiyor; uygulama imajına girmiyor (D29'daki kural yalnızca bizim kodumuz için).
  - **Bağımlılık bedeli 2:** RAGAS'ın kullandığı instructor (`jiter<0.15`) yüzünden `openai` paketi 3.58'den 3.3'e indi. uv tek bir kilit dosyası tuttuğu için bu uygulamayı da etkiliyor. Testler, doğrudan LLM çağrısı ve uçtan uca soru sorunsuz. İleride `langchain-openai` daha yeni bir `openai` isterse çakışabilir.
  - **Bakım:** 0.4.3 ile 0.4.4 arasında 10 ay var.
- **RAGAS içeride ne yapıyor** (`ragas/metrics/collections`, kaynak kodundan):
  - **Faithfulness:**
    1. Hakem cevabı atomik iddialara bölüyor.
    2. Hakem her iddia için bağlamdan çıkarılabilir mi diye karar veriyor (NLI).
    3. Puan = desteklenen iddia / tüm iddialar. İddia yoksa (ret cevabı) `NaN`; retler bu yüzden puanlanmıyor, kendi metriğimizle ölçülüyor (8/8).
  - **Answer relevancy:**
    1. Hakem cevaba bakıp "bu cevap hangi soruya verilmiş?" sorusunu yazıyor ve kaçamak (noncommittal) cevapları işaretliyor.
    2. Puan = üretilen soru ile gerçek soru arasındaki kosinüs benzerliği (e5, `query:` önekiyle); kaçamak cevapta 0.
    3. RAGAS bunu `strictness` kez aynı prompt'la soruyor; temperature 0'da sorular aynı çıkacağı için `strictness=1`.
- **Bulunan hata: kaynak etiketi cezası.**
  - İlk denemede hakeme chunk'ların düz metni verildi. Hakem, cevaptaki `[bge_m3, s.7, §4.2]` etiketini ayrı bir iddia olarak çıkardı ve bağlamda bulamadığı için "desteklenmiyor" dedi. Doğru bir cevap (q03) 0,67 aldı.
  - Kaynak gösteren her cevap haksız yere ceza alıyordu; yani projenin temel özelliği puanı düşürüyordu.
  - **Düzeltme:** Hakeme bağlam, cevap modelinin gördüğü biçimde (`format_docs`: etiket + metin) veriliyor. q02 ve q03 1,0'a çıktı; answer relevancy değişmedi (bağlam kullanmıyor). Testle sabitlendi.
- **Sonuç** (derinlik 20 cevapları, D38; 30 cevap; 0 puanlanamayan; soru başına 97–270 sn, toplam ~1,5 saat, MacBook Air M4):

| | Faithfulness | Answer relevancy |
|---|---|---|
| Tümü (30) | **0,910** | **0,877** |
| Elle "doğru" (24) | 0,944 | 0,881 |
| Elle "yanlış" (6) | 0,770 | 0,860 |

- **RAGAS ile elle doğruluk karşılaştırması:**
  - Faithfulness < 1 olan 7 cevaptan 3'ü gerçekten yanlış (q21, q39, q44); 4'ü doğru (q22, q24, q35, q43).
  - Yanlış cevaplardan 3'ü faithfulness 1,0 aldı (q14, q26, q33).
  - **Hakemin doğru yakaladığı örnek (q44):** "ReAct, CoT'den daha iyi" iddiası reddedildi, gerekçe doğru: "27,4 EM < 29,4 EM". Tabloyu 4B cevap modeli yanlış okudu, 12B hakem doğru okudu.
  - **Hakemin yanıldığı örnek (q22):** "W = 4096 token" iddiası bağlamda açıkça yazıyor; hakem aynı paragraftaki 131K ve 16K sayılarına takılıp reddetti.
  - **Faithfulness'ın tanım gereği kaçırdıkları:**
    - q33: Model yanlış satırı okudu (BM25 yerine SBERT), ama yazdığı sayılar bağlamda var: "sadık ama yanlış".
    - q14, q26: Bağlamdaki doğru ama soruyu cevaplamayan bilgiler.
  - **Answer relevancy bu sette ayırt edici değil:** Tüm cevaplar 0,79–0,92 aralığında; yanlışlar da soruyla "ilgili".
- **Sonuçlar:**
  1. **Faithfulness doğruluğu değil, sadakati ölçer.** "Bağlamda olmayan bir şey söyledi mi?" sorusunu cevaplar; "doğru soruyu doğru cevapladı mı?" sorusunu cevaplamaz. Uydurmayı yakalamak için iyi, yanlış okumayı ya da yanlış satır seçmeyi yakalamak için değil.
  2. **Hakem de hata yapar** (q22). Puanlar bir ölçüm aracıdır, gerçek değildir. Hakemin kendisi de örnekleme ile kontrol edilmeli.
  3. **Doğruluk için referans gerekir:** Beklenen cevaplar elimizde. RAGAS'ın referanslı ölçütleri (ör. answer correctness / factual correctness) ya da beklenen cevapla karşılaştıran bir hakem prompt'u bir sonraki adım olabilir; aynı hakemle ölçülmeli.
- **Süre:** 30 cevap ~1,5 saat. Bu yüzden tam eval CI'da değil, birleştirmeden önce yerelde çalışıyor (CLAUDE.md'deki iki katmanlı eval).

### D40. Referanslı doğruluk: RAGAS AnswerAccuracy, elle etiketlerle %90 uyum
- **Neden:** Faithfulness doğruluğu ölçmüyor; "sadık ama yanlış" cevaplara tam puan veriyor (D39, q33). Beklenen cevaplar elimizde olduğu için cevabı doğrudan onlarla karşılaştıran bir ölçüt eklendi.
- **Değerlendirilen RAGAS ölçütleri** (kaynak kodundan):
  - **AnswerAccuracy** (NVIDIA'nın çift hakem yaklaşımı): Hakem cevabı referansla karşılaştırıp 0 (uyuşmuyor), 2 (kısmen) ya da 4 (tam) diyor. İkinci bir prompt aynı işi cevap ile referansın yerleri değiştirilmiş olarak yapıyor. Puan = iki puanın ortalaması / 4. 0,25 ve 0,75, iki hakemin farklı karar verdiği durumlar. Soru başına 2 kısa çağrı. **Seçildi.**
  - FactualCorrectness: Cevap ve referans iddialara bölünüp iki yönde karşılaştırılıyor. Elendi: beklenen cevaplarımız ayrıntılı, kısa ama doğru cevaplar recall yönünde haksız ceza alır.
  - AnswerCorrectness: İddia düzeyinde F1 + embedding benzerliği. Elendi: benzerlik "konudan bahsetmeyi" ödüllendirir, q33 tipi hataları gizler.
- **Tasarım:**
  - Bütün cevaplanabilir sorular (41) puanlanıyor. Ret cevabı yanlış bir cevaptır; LLM'e sorulmadan 0 alıyor.
  - "Dokümanda yok" soruları burada değil, ret oranıyla ölçülüyor.
  - RAGAS, bozuk JSON'da yeniden deneyip sessizce `NaN` döndürüyor; bizim kodumuz `NaN`'ı sayıyor (bu koşuda 0).
  - `--metrics answer_accuracy` ile yalnızca bu ölçüt çalışıyor: 41 soru 9 dakika (faithfulness ile birlikte ~1,5 saat).
- **Sonuç** (derinlik 20 cevapları, gemma3:12b, Apple M4):
  - Ortalama 0,433.
  - Puan dağılımı: 0 → 11 soru, 0,25 → 4, 0,5 → 14, 0,75 → 9, 1,0 → 3.

| "Doğru" eşiği | Hakeme göre doğru | Elle etiketlerle uyum |
|---|---|---|
| **≥ 0,5** (kısmen ya da tam) | 26 (elle: 24) | **37/41 (%90)** |
| = 1,0 (tam) | 3 | 20/41 |

- **Faithfulness'ın kaçırdıklarını yakalıyor:** q33 (yanlış tablo satırı) 0,25, q26 0,25, q21 0,25. Faithfulness q33 ve q26'ya 1,0 vermişti.
- **Ayrışmalar (≥ 0,5 eşiğinde, 4 soru):**
  - q44, q39, q14: Hakem 0,5 verdi, elle "yanlış" saymıştım. Üçü de yarı doğru: q44'te en iyi yöntem doğru, "ReAct daha mı iyi?" yanlış; q39'da E5 kısmı doğru, Contriever kısmı eksik. Elle değerlendirmede karşılaştırma ve evet/hayır sorularında daha katı davranmışım.
  - q23: Elle doğru, hakem < 0,5. Cevap doğru sonuca varıyor ama beklenen cevaptaki "~100B parametre" bilgisini atlıyor.
- **Eşik seçimi:** Sonuçlara bakıldıktan sonra seçildi. Ama yalnızca iki doğal seçenek karşılaştırıldı ("kısmen veya daha iyi" ve "tam"); uyumu artırmak için ara değerler denenmedi.
  - "= 1,0" kullanışsız: NVIDIA prompt'u "bütün sayılar ve terimler eşdeğer" diyor; ayrıntılı referanslarımız yüzünden doğru cevapların çoğu 0,5–0,75 alıyor.
- **Türlere göre ortalama:**

| Tür | Ortalama |
|---|---|
| Tek sayfa | 0,600 |
| Karşılaştırma | 0,500 |
| Şekil | 0,281 |
| Tablo | **0,250** |

  - Tablo zayıflığı (D36, D38) otomatik ölçümde de görülüyor.
- **Karar:** Tam eval'in ana doğruluk ölçütü "answer accuracy ≥ 0,5 oranı" (bu koşuda 26/41). Ortalama ile birlikte raporlanacak. Elle sayım artık yalnızca hakemi örnekleme ile kontrol etmek için yapılacak.
- **Sınırlar:**
  - Tek koşu, tek hakem.
  - Referansları cevap modeliyle aynı bilgiden ben (Claude) yazdım. 20'si elle, 29'u kanıtla doğrulandı (D35).
  - %90 uyum 41 soruya dayanıyor; ayrışan 4 sorunun hepsi "yarı doğru" türünden.

### D41. Langfuse: yerelde Docker ile (self-host v4), LangChain callback'i
- **Karar:** Langfuse yerelde, `infra/docker-compose.obs.yml` (profil `obs`).
  - Gerekçeler: Ücretsiz; izler (sorular, getirilen parçalar) bilgisayardan çıkmıyor. Kişisel belgelerle çalışılırsa önemli.
  - Alternatif: Langfuse Cloud ücretsiz katmanı. Kurulum yok, ama veri dışarı gidiyor.
- **Kaynaktan doğrulananlar** (tahmin edilmedi):
  - Sunucu artık **v4**. Resmî compose dosyası (langfuse/langfuse `main`) okundu; imajlar en son sürüme, **4.88.0**'a sabitlendi (neredeyse her gün sürüm çıkıyor).
  - Python SDK **5.2.0**. İzleri OpenTelemetry ile gönderiyor; bağımlılıkları hafif (`langchain-community` yok). Ekleyince hiçbir paketin sürümü düşmedi.
- **Resmî dosyadan farklar:**
  - AI gateway yok. LLM çağrılarını Langfuse üzerinden yönlendiren isteğe bağlı bir proxy; hiçbir servis ona bağımlı değil.
  - `TELEMETRY_ENABLED=false`: Langfuse'a kullanım istatistiği gitmiyor.
  - Bilgisayara açılan tek port web arayüzü (3000), o da yalnızca `127.0.0.1`'e. Resmî dosyada 3000 ve MinIO'nun portu bütün ağ arayüzlerine açıktı. Diğer servisler yalnızca Docker'ın iç ağında.
  - ~100 ortam değişkeninden yalnızca gerekenler alındı.
  - İlk açılışta organizasyon, proje, API anahtarları ve giriş kullanıcısı `LANGFUSE_INIT_*` ile otomatik oluşturuluyor; arayüzde kayıt gerekmiyor. Giriş e-postası yerel bir ad (`admin@example.com`); gerçek adres kullanılmadı.
- **Ayrı compose dosyası neden:** Parolalar `${VAR:?...}` ile zorunlu; eksikse açık bir hata veriliyor. Ama compose bu kontrolü profili kapalı servisler dahil dosyanın tamamında yapıyor. Ana dosyada olsaydı, `infra/.env` olmayan bir makinede (ör. yeni bir klon) `docker compose up -d qdrant` da hata verirdi. Bu test edilerek görüldü.
- **Parolalar:** `infra/make_secrets.py`, `secrets` modülüyle (kriptografik rastgelelik) üretip `infra/.env` dosyasına yazıyor (izin 600, git'e girmiyor).
  - Dosya varsa üzerine yazmıyor: veritabanları ilk parolalarıyla kuruldu, yeni parolalar Langfuse'u kendi verisinden kilitler.
  - Uygulamanın 3 ayarını (`LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_BASE_URL`) ana `.env`'ye ekliyor.
  - Hiçbir parolayı ekrana yazdırmıyor.
- **Uygulama tarafı (`app/tracing.py`):**
  - LangChain her adımın başında ve sonunda callback'leri çağırıyor. Langfuse'un `CallbackHandler`'ı bu olaylardan soru başına iç içe bir iz ağacı kuruyor: girdiler, çıktılar, süreler, token sayıları.
  - **Tuzak:** `pydantic-settings` `.env`'yi okuyor ama ortam değişkenlerine yazmıyor; SDK ise yalnızca ortam değişkenlerine bakıyor. Bu yüzden istemci ayarlardan açıkça oluşturuluyor (`Langfuse(public_key=..., secret_key=..., base_url=...)`). Handler istemciyi public key ile buluyor (singleton, SDK kaynağından).
  - Anahtar yoksa hiçbir şey import edilmiyor ve gönderilmiyor; testle sabitlendi.
  - İzlerde etiketler var (retriever, model). Bir cevap eval koşusunun bütün soruları tek bir oturumda (`langfuse_session_id`) toplanıyor.
  - Zincirin adımlarına `run_name` verildi: `query`, `translate`, `retrieve`, `format_context`, `generate`. İzlerde `RunnableSequence` gibi genel adlar yerine bunlar görünüyor.
- **İzin geldiği doğrulandı (API ile, arayüze bakmadan):**
  - v4'te eski `GET /api/public/traces` kaldırılmış ("events_only mode"). Gerçek zamanlı okuma `GET /api/public/v2/observations` ile; sunucunun OpenAPI dosyasından bulundu.
  - Bir soru = 32 gözlem.
  - İlk koşu (soğuk): toplam 8,70 sn = çeviri 3,68 + arama 0,22 (dense 0,216, BM25 0,003) + cevap 4,79.
  - Aynı soru ikinci kez: toplam 2,03 sn = çeviri 0,54 + arama 0,04 + cevap 1,46.
  - İlk koşuda Ollama modeli soğuk yüklüyordu. Aynı soru olduğu için Ollama'nın prompt önbelleği de etkili olabilir; iki etki ayrıştırılmadı.
- **Kaynak ölçümü** (`docker stats`, Apple M4, Docker'a 8 GB ayrılmış):
  - Langfuse ~3,1 GB bellek: web 1,2 GB, worker 0,9 GB, ClickHouse 0,9 GB, diğerleri < 0,1 GB.
  - İmajlar ~4 GB disk.
  - Hakem modeliyle (gemma3:12b, ~8 GB, Docker dışında Ollama) aynı anda çalışınca 16 GB zorlanabilir: tam eval sırasında Langfuse kapatılmalı.
- **Güvenlik notu:** Giriş parolası ve API anahtarları yalnızca yerel `.env` dosyalarında. Arayüz yalnızca bu bilgisayardan erişilebilir.

### D42. CI'da hızlı eval: chunk dosyası GitHub Release'te, Qdrant bellekte
- **Sorun:** Hızlı eval chunk'lara (BM25 ve vektörler için) ve Qdrant'taki indekse ihtiyaç duyuyor. PDF'ler, chunk'lar ve indeks git'te değil (CLAUDE.md); CI'da Qdrant sunucusu da yok.
- **Değerlendirilen seçenekler:**
  - A) Sıkıştırılmış chunk dosyasını (0,4 MB) git'e koymak.
  - **B) GitHub Release eki (asset) olarak yayımlamak. Seçildi (kullanıcı kararı):** Türetilmiş veri repoda değil, release'te duruyor; "indeks verisi git'e girmez" kuralı değişmiyor.
  - C) CI'ın PDF'leri arXiv'den indirip Docling ile ayrıştırması. Elendi: yavaş (Docling M4'te bile 2,5 dk); arXiv'e her push'ta yük biniyor; arXiv erişilemezse CI kırılıyor.
- **Lisans (CC BY 4.0, hukuki metin okundu):**
  - Madde 2(a)(1): Materyalin tamamen ya da kısmen paylaşılmasına ve uyarlanmış materyal paylaşılmasına izin veriyor.
  - Madde 3(a)(1): Paylaşan kişi yazarları, (varsa) telif bildirimini, lisans bağlantısını, materyalin bağlantısını ve **yapılan değişiklikleri** belirtmeli.
  - Madde 3(a)(2): Bu bilgiler, onları içeren bir kaynağa bağlantı vererek de sağlanabilir.
  - Release'e yükleme de "paylaşma" sayılıyor; şartlar B için de geçerli.
  - `data/SOURCES.md`'de yazarlar, lisans bağlantısı ve değişiklik listesi **eksikti**. Eksiklik ham PDF'lerin indirilmesi için de vardı; bu iş sırasında görüldü ve "Attribution" bölümü eklendi.
    - Yazarlar arXiv API'sinden alındı.
    - Telif bildirimleri ayrıştırılmış metinde arandı. vLLM'de "© 2023 Copyright held by the owner/author(s)" (ACM, SOSP '23) var. Docling'deki ACM metni, örnek olarak gösterilen başka bir makalenin (DocLayNet) sayfasına ait.
  - Release'e `NOTICE.md` ekleniyor: lisans bağlantısı, yazarlar, değişiklikler.
- **Nasıl çalışıyor (`eval/ci_data.py`):**
  - `build` (yerelde):
    - `data/chunks.jsonl`'ü deterministik olarak sıkıştırıyor (`mtime=0`: aynı içerik, aynı `.gz`).
    - Etiketi içeriğin SHA-256 özetinden türetiyor (`ci-data-93c3e5c62725`) ve `eval/ci_data.json`'a yazıyor (etiket, özet, 1734 chunk, 18 makale).
    - Kullanıcının çalıştıracağı `gh release create` komutunu veriyor.
    - Her chunk sürümünün kendi release'i var; eskiler silinmiyor.
  - `verify` (CI): İndirilen dosyanın özeti kayıtla uyuşmazsa CI duruyor.
  - **Bayatlık koruması:** Bir test, yereldeki `data/chunks.jsonl` ile kayıtlı özeti karşılaştırıyor. Chunking değişip yeni release yayımlanmazsa yerelde kırılıyor; CI eski chunk'larla ölçmüyor.
- **Bellekte Qdrant:** `QDRANT_URL=:memory:` olunca `get_vectorstore` sunucuya bağlanmak yerine chunk'ları işlem başına bir kez vektöre çevirip bellekte indeksliyor.
  - Aynı ayar `app.ask` için de çalışıyor.
  - Sonuçlar sunucuyla birebir aynı (R@5 0,768, MRR 0,509, evidence recall@5 0,587). M4'te 1734 chunk 25 sn'de vektöre çevriliyor.
- **CI işi (`fast-eval`):**
  1. Chunk dosyasını indir ve özetini doğrula.
  2. e5-small'ı önbellekten al (`actions/cache`).
  3. Hızlı eval'i çalıştır.
  4. Sonuç dosyasını ve logu artifact olarak sakla.
  - Birim testlerinden ayrı bir iş: hangisinin kırıldığı ayrı görünüyor.
  - Action sürümleri GitHub'dan kontrol edildi: `checkout@v7`, `cache@v6`, `upload-artifact@v7`.
- **Kalite kapısı:** `--min-recall5` ve `--min-evidence5` bayrakları; eşik altında eval hata koduyla çıkıyor. Eşikler önce CI'da ölçülüp sonra kondu.
- **İlk CI ölçümü** (GitHub Actions, Linux x86_64, CPU):
  - Recall@5 0,768, MRR 0,509, evidence recall@5 0,587; **41 sorunun hiçbirinde sıralama Mac'ten (M4, MPS) farklı değil.**
  - Vektöre çevirme 217 sn (M4'te 25 sn); iş toplam ~4 dk.
  - Eşikler: Recall@5 ≥ 0,74, evidence recall@5 ≥ 0,55 (yaklaşık bir soru aşağısı). Tam mevcut değer seçilmedi: bir sorunun bir sıra kayması CI'ı kırar ve başka yerde kazanç getiren bilinçli değişiklikleri engellerdi. Eşik ancak bilerek, gerektiren değişiklikle birlikte düşürülür.
- **İyileştirme fırsatı (yapılmadı):** Vektörler chunk özeti + model adıyla önbelleğe alınırsa her koşuda 3,5 dk kazanılır (ör. Qdrant'ın diske yazan yerel modu + `actions/cache`). Şimdilik erken optimizasyon.

### D43. HTTP API: FastAPI, zincir başlangıçta bir kez kuruluyor
- **Neden FastAPI:** İstek ve yanıt şemaları Pydantic ile tanımlanıyor; gelen JSON otomatik doğrulanıyor (boş soru → 422). `/docs` adresinde etkileşimli dokümantasyon kendiliğinden oluşuyor. Yaygın kullanılan bir Python API çatısı.
  - Alternatifler: Flask (şema doğrulama ve otomatik dokümantasyon yok, elle yazılır), Django (bir API için fazla ağır).
- **Uç noktalar** (`app/api.py`):
  - `POST /ask`: cevap, türü (answer/partial/refusal), İngilizce sorgu, kaynaklar (etiket, makale, sayfalar, bölüm, chunk metni), uydurma etiketler, süre, modeller. `app.ask`'ın ekrana yazdığı her şey JSON olarak.
  - `GET /health`: Qdrant'taki indeksin nokta sayısı; ulaşılamazsa 503.
- **Zincir bir kez kuruluyor:** FastAPI'nin `lifespan` mekanizmasıyla, uygulama açılırken. Embedding modelini yüklemek ~11 sn sürüyor; her istekte tekrarlanmıyor.
- **Uç nokta senkron (`def`):** `chain.invoke` senkron. FastAPI senkron uç noktaları ayrı bir iş parçacığı havuzunda çalıştırıyor; bir istek LLM'i beklerken diğerleri bloklanmıyor. `async def` kullanılsaydı senkron çağrı olay döngüsünü (event loop) kilitlerdi.
- **Hata kodları:** LLM sunucusuna ulaşılamazsa (`openai.APIConnectionError`, `APITimeoutError`) 500 değil **503** dönüyor. "Sunucu hatası" yerine "bağımlı servis yok" bilgisi veriliyor.
- **Test edilebilirlik:** `create_app(engine_factory)` testlerde sahte bir motor (sahte LLM ve retriever) alıyor. 8 test Ollama, Qdrant ve `.env` olmadan çalışıyor. Bunun için iz kaydı açık değilse `flush()` çağrılmıyor; `flush()` ayarları okuyup `.env` istediği için CI'da kırılırdı.
- **Gerçek deneme** (Apple M4, qwen3:4b-instruct, `dense_tr_bm25_en`): Başlangıç ~11 sn. `/health` 1734 chunk gösterdi. QLoRA sorusu 10,1 sn'de doğru ve kaynaklı cevaplandı; uydurma etiket yok.

### D44. Arayüz: Streamlit, API'nin ince istemcisi
- **Neden Streamlit:** Yalnızca Python ile, HTML/JavaScript yazmadan etkileşimli bir sayfa. Veri ve ML demolarında yaygın; CLAUDE.md'deki seçim.
  - Alternatifler: Gradio (benzer, daha çok model demoları için), React (ayrı bir frontend projesi; bu aşama için fazla).
- **Mimari: ince istemci.** Sayfa (`ui/app.py`) yalnızca API'yi HTTP ile çağırıyor (`API_URL`); model yüklemiyor.
  - Artıları: Arayüz ve API ayrı konteynerlerde çalışabiliyor; embedding modeli ve LLM istemcisi tek yerde (API) duruyor; başka istemciler (G3'teki MCP sunucusu) aynı API'yi kullanabilecek.
  - Bedeli: Arayüz için API'nin de açık olması gerekiyor.
- **Streamlit'in çalışma modeli:** Her etkileşimde (düğme, metin) betik baştan sona yeniden çalışıyor. Son cevap `st.session_state`'te tutuluyor, yoksa başka bir şeye tıklayınca ekrandan kaybolurdu. Örnek soru düğmeleri soru kutusunu `on_click` geri çağrısıyla dolduruyor.
- **Tıklanabilir kaynaklar:**
  - Her kaynak açılır bir kutu: başlık etiket ve bölüm, içerik LLM'e verilen chunk metni.
  - API her kaynak için PDF'i tam o sayfada açan bir bağlantı döndürüyor (`https://arxiv.org/pdf/<id>#page=N`; tarayıcıların PDF görüntüleyicileri `#page=N` ekini tanıyor). arXiv kimliği `SOURCES.md`'den okunuyor; bilinmeyen bir belgede bağlantı `None`.
- **Test edilebilirlik:**
  - API çağrısı ve hata mesajları Streamlit'ten bağımsız bir modülde (`ui/client.py`). `httpx.MockTransport` ile 8 test, CI'da çalışıyor.
  - Sayfanın kendisi Streamlit'in `AppTest` aracıyla tarayıcısız test ediliyor (2 test; `ui` grubu gerektiği için CI'da atlanıyor).
  - Tuzak: `AppTest.from_file` göreli yolları çalışma klasörüne değil, çağıran dosyanın klasörüne göre çözüyor; mutlak yol verildi.
- **Gizlilik:** Streamlit varsayılan olarak kullanım istatistiği gönderiyor; `.streamlit/config.toml` ile kapatıldı (`gatherUsageStats = false`). Sunucu yalnızca `127.0.0.1`'de dinliyor.
- **Bağımlılık:** Streamlit (pandas, pyarrow vb.) ayrı bir `ui` grubunda; API imajına girmiyor.
- **Uçtan uca deneme** (gerçek API, `AppTest` ile):
  - "Mistral 7B, MMLU'da Llama 2 13B'yi kaç puan geçiyor?" sorusu 9,6 sn'de "60,1 − 55,6 = 4,5 puan" diye doğru cevaplandı; 5 kaynak listelendi, ilk kaynağın bağlantısı PDF'in 5. sayfasını açıyor.
  - D36'da bu soru (q25) reddedilmişti; kol derinliği 20 ile iki satır birlikte gelmiş olabilir (tek koşu).

### D45. Docker: tek Dockerfile iki hedef, Mac'te LLM bilgisayarda, compose profilleri
- **İmajlar** (`infra/Dockerfile`, uv'nin resmî Docker rehberine göre):
  - uv ikili dosyası resmî imajdan sabit sürümle (0.13.9) kopyalanıyor.
  - Bağımlılıklar ayrı bir katmanda ve önbellekli (`--mount=type=cache`, `--no-install-project`): yalnızca `uv.lock` değişince yeniden kuruluyor; kod değişikliği ~saniyeler.
  - Kod `UV_COMPILE_BYTECODE=1` ile derleme anında bytecode'a çevriliyor. Çalışma zamanında root değil `app` kullanıcısı.
  - `api` hedefi: ana bağımlılıklar, Linux'ta PyTorch'un CPU sürümü (`2.15.0+cpu`, CUDA yok; D23). **2,17 GB.**
  - `ui` hedefi: yalnızca `ui` grubu (`--only-group ui`: Streamlit, httpx, pydantic-settings), PyTorch yok. **882 MB.**
  - `.dockerignore`: `.env`, `.git`, `data/`, `docs/`, `tests/` imaja girmiyor.
- **Veri imajda değil:** `data/` API konteynerine salt okunur bağlanıyor (BM25 için chunk'lar, `SOURCES.md`). Embedding modeli bir volume'a bir kez indiriliyor (`hf_cache`).
- **Mac'te LLM konteynerde değil:** Docker'ın dokümantasyonuna göre konteynerlere GPU geçişi (`--gpus`) yalnızca Windows'ta, WSL 2 ile var. Mac'te Ollama konteynerde yalnızca CPU ile, çok yavaş çalışırdı.
  - Bu yüzden varsayılan kurulumda LLM bilgisayarda (Metal); API konteyneri ona `host.docker.internal` üzerinden ulaşıyor.
  - Ollama yalnızca `127.0.0.1`'i dinlese de Docker Desktop bu bağlantıyı yönlendiriyor (denendi: 8,9 sn'de cevap).
  - Linux'ta `host.docker.internal` kendiliğinden yok; `extra_hosts: host-gateway` ile eklendi.
- **Profiller** (CLAUDE.md):
  - Varsayılan: Qdrant + API + arayüz.
  - `dev`: Ollama konteyneri, `ollama/ollama:0.40.19` (Linux/Windows).
  - `gpu`: vLLM, `vllm/vllm-openai:v0.34.0`, NVIDIA GPU, ~11 GB imaj; Mac'te **test edilmedi**.
  - `obs`: Langfuse (D41).
  - Hangi LLM'in kullanılacağı kodda değil, tek bir değişkende: `DOCKER_LLM_BASE_URL`. Model sunucusu kuralının Docker'daki karşılığı.
  - İmaj etiketleri ve mimarileri Docker Hub API'sinden kontrol edildi (Ollama ve vLLM: arm64 + amd64).
- **Ağ:** Ana compose ve Langfuse compose aynı proje adını (`infra`) taşıyor, yani aynı Docker ağında. API konteyneri izleri `langfuse-web:3000` adresine gönderiyor (denendi: izler geldi). Bütün portlar yalnızca `127.0.0.1`'de.
- **Bulunan hata: Langfuse kapalıyken her istek ~7 sn bekliyordu.**
  - Ölçüm: zincir 1,96 sn, istek 10,06 sn; zincir 5,37 sn, istek 11,89 sn.
  - Neden: API her istekten sonra `flush()` çağırıyordu. `flush()` bekleyen izleri gönderip bitmesini bekliyor; Langfuse yokken SDK yeniden denedikçe istek de bekliyordu.
  - SDK izleri zaten arka planda kendi iş parçacığında gönderiyor. `flush()` yalnızca hemen kapanan CLI komutları için gerekli.
  - Düzeltme: API'de `flush()` yok. Ölçüm: Langfuse kapalıyken istek 3,32 sn / zincir 3,25 sn; Langfuse açılınca izler yine geliyor.
- **amd64:** Mac'te emülasyonla (QEMU) derlemek yavaş ve ~2 GB ek disk istiyordu (boş alan 15 GB). Bunun yerine CI'a `docker` işi eklendi: GitHub'ın amd64 makinelerinde iki imaj her push'ta derleniyor ve kısa bir duman testi çalışıyor (CPU'lu PyTorch, arayüzde PyTorch yok). İmajlar hiçbir yere yüklenmiyor.
- **Disk:** Derleme sırasında boş alan 8,9 GB'a düştü. `docker builder prune` ve `docker image prune` ile 15 GB'a çıktı. README'de Docker Desktop'a disk sınırı konması öneriliyor.

### D46. Varsayılan retriever `hybrid_en`: D32'nin kararı büyük eval setinde tersine döndü
- **Nasıl ortaya çıktı:** README'nin sonuç tablosu için dört varyant aynı koşullarda yeniden ölçüldü (49 soru, 18 makale, kol derinliği 20, e5-small, Apple M4). D32'deki karar 20 soru, 5 makale, derinlik 5 ve yalnızca sayfa düzeyindeki ölçütle verilmişti.
- **Hızlı eval** (41 cevaplanabilir / 25 kanıtlı soru):

| Varyant | Sayfa R@5 | R@10 | MRR | Evidence recall@5 | `term` R@5 | `paraphrase` R@5 | `inference` R@5 |
|---|---|---|---|---|---|---|---|
| dense (TR) | 0,561 | 0,780 | 0,512 | 0,407 | 0,500 | 0,571 | 0,636 |
| bm25_en | 0,695 | 0,829 | 0,580 | 0,353 | 0,844 | 0,643 | 0,545 |
| **hybrid_en** | **0,780** | 0,866 | 0,539 | **0,707** | 0,719 | 0,893 | 0,727 |
| dense_tr_bm25_en (eski varsayılan) | 0,768 | 0,866 | 0,509 | 0,587 | 0,719 | 0,893 | 0,682 |

- **Cevap düzeyinde doğrulandı** (kural: arama değişikliği ölçülmeden birleştirilmez; D33'te arama iyileşip cevaplar iyileşmemişti):

| | dense_tr_bm25_en | hybrid_en |
|---|---|---|
| Answer accuracy ≥ 0,5 (hakem gemma3:12b) | 26/41 | **29/41** |
| Answer accuracy ortalaması | 0,433 | **0,470** |
| `paraphrase` soruları doğru | 11/14 | **13/14** |
| Doğru ret | 8/8 | 8/8 |
| Gecikme (ortanca) | 10,1 sn | 9,9 sn |

- **Değişen cevaplar elle okundu; hakemin kararları gerçek değişikliklere karşılık geliyor:**
  - **Kazanılanlar:**
    - q05: Ret → doğru "query:/passage:". D34'teki kardeş makale sorunu çözüldü.
    - q21: "belleğin tümünü kullanabiliyor" → doğru "%20,4–38,2".
    - q23: Artık doğru sayfayı (s.4) kaynak gösteriyor.
    - q26: "Inner Monologue" → doğru Standard / CoT / Act-only.
  - **Kaybedilen:** q36 (doğru cevap → ret).
- **Neden D32'den farklı:**
  - D32'de iki dense kol, eşit ağırlıklı RRF'de BM25'in tek kolunu bastırıyordu (q13). Derin listelerde (20) ve anlamca sorulan sorularda bu tersine dönüyor gibi görünüyor: İngilizce çeviriyle yapılan dense arama tam bu tür sorularda güçlü (`paraphrase` 13/14). Bu bir açıklama; ayrıca ölçülmedi.
  - **Ders:** Küçük ve terim ağırlıklı bir eval setiyle verilen kararlar, set büyüyünce yeniden ölçülmeli. D32'de "Aşama 7'de yeniden ölçülecek" notu vardı; ölçüm yapılınca karar değişti.
- **Değişiklikler:**
  - `RETRIEVER=hybrid_en` (config, `.env.example`).
  - CI kalite kapısı `hybrid_en` için: R@5 ≥ 0,75, evidence recall@5 ≥ 0,67 (yaklaşık bir soru aşağısı).
  - **`eval.run --fast` artık varsayılan olarak `.env`'deki retriever'ı ölçüyor.** Önce koda yazılı `dense`'i ölçüyordu; elle çalıştıran biri sistemin kullanmadığı bir retriever'ın sonucunu görebilirdi. Bu, kapı denenirken fark edildi.
- **Sınırlar:** 41 soru, tek koşu, tek hakem. +3 soru anlamlı ama kesin değil. Ek dense kol aramaya ~9 ms ekliyor; LLM'in süresi yanında önemsiz.

### D47. Büyük/küçük harf dayanıklılığı: derlemden çıkarılan adlarla truecasing
- **Kullanıcı gözlemi:** Aynı soru farklı harf düzeniyle sorulunca cevap değişebiliyordu.
- **Ölçüm** (41 cevaplanabilir soru tamamen küçük harfle, Türkçe kurallarla: I → ı, İ → i; varsayılan `hybrid_en`):
  - Evidence recall@5 0,707 → **0,493**; Recall@5 0,780 → 0,695.
  - Getirilen 5 chunk'tan ortalama 3,9'u aynı kalıyor; yalnızca 12/41 soruda küme birebir aynı.
- **Hangi bileşen?** Etki iki kaynağa ayrıldı (evidence recall@5):

| Durum | Evidence recall@5 |
|---|---|
| Orijinal | 0,707 |
| Yalnızca Türkçe soru küçük harf (dense e5) | 0,613 |
| Yalnızca çeviri küçük harfli sorudan | **0,507** |
| İkisi birlikte | 0,493 |

  - Düşüşün çoğu **çeviriden**: model küçük harfli adları tanımıyor. "ares" çeviride kayboluyor ("what does it measure?"); "react" "React" (JavaScript kütüphanesi) oluyor.
  - Kontrol: Çeviri belirlenimci. Orijinal soruların bugünkü çevirisi kayıtlılarla 41/41, aynı sorunun iki çevirisi 10/10 aynı. Yani değişen 31/41 çevirinin nedeni gerçekten harf durumu.
- **Çözüm: truecasing** (`app/truecase.py`). Soru zincire girer girmez, tamamen küçük harfle yazılmış bilinen adlar standart yazımlarına çevriliyor.
  - Sözlük elle yazılmadı, derlemden çıkarıldı (791 ad):
    - "Ad gibi" kelimeler: ilk harften sonra büyük harf, ya da rakamla birlikte büyük harf içerenler (QLoRA, vLLM, ARES, ReAct, ColBERTv2, GPT-4, MMLU).
    - `SOURCES.md`'deki makale adları (Ragas, Mistral, Contriever).
  - İki bulgu kuralı değiştirdi:
    1. Adlar URL'lerde küçük harfle geçiyordu (`github.com/artidoro/qlora`). URL ve yol parçaları sayımdan çıkarıldı. "Hiç küçük harfle geçmiyor" şartı, "en fazla %10 küçük harfle geçiyor" oldu ("vllm" bir kez, "vLLM" onlarca kez).
    2. Derlemde en sık büyük harfli yazım başlıklardan geliyordu ("3 QLORA Finetuning"). Tamamı büyük harfli olmayan yazım tercih ediliyor: QLoRA, Ragas, Self-RAG.
  - **Güvenlik önlemleri:**
    - Yalnızca **tamamen küçük harfle yazılmış** kelimeler değişiyor; kullanıcının büyük harfle yazdığı ad olduğu gibi kalıyor.
    - Yalnızca baş harfi büyük kelimeler (yazar adları) otomatik listeye girmiyor; "Kim" girseydi Türkçe "kim" soru kelimesi bozulurdu.
    - Türkçe ı/i katlanıyor ("ıssup" → ISSUP).
    - Eval setindeki küçük harfli sorularda değişen 39 kelimenin hepsi ad; Türkçe kelime yok.
- **Sonuç** (`uv run python -m eval.robustness`, Apple M4, qwen3:4b-instruct çeviri):

| | Recall@5 | Evidence recall@5 |
|---|---|---|
| Orijinal | 0,780 | 0,707 |
| Orijinal + truecasing | 0,780 | 0,707 |
| Küçük harf | 0,695 | 0,493 |
| **Küçük harf + truecasing** | **0,805** | **0,707** |

  - Küçük harf kaybı tamamen kapandı; orijinal sorular etkilenmedi (truecasing onlarda hiçbir şeyi değiştirmiyor).
  - Soru bazında yalnızca q23 (biraz kötü) ve q31 (iyi) farklı; çeviri birkaç kelime farklı.
- **Gerçek sistemde:** "ares, bir rag sistemini..." ile "ARES, bir RAG sistemini..." artık aynı çeviri, kaynak ve cevabı veriyor.
- **Uygulama:** Zincirin ilk adımı (`truecase`, izlerde görünüyor); API, CLI, cevap eval'i ve hızlı eval aynı adımı kullanıyor. Sözlük açılışta bir kez kuruluyor. 5 test.
- **Sınırlar:**
  - Derlemde ad olarak geçmeyen bir adı (yeni bir model) düzeltemez.
  - "llama" hayvan olarak da geçtiği için listede yok; "llama 2" yazılırsa düzeltilmez.
  - Dayanıklılık testi LLM gerektirdiği için CI'da değil, yerelde çalışıyor.

### D48. Model karşılaştırması: Qwen3 4B ile Qwen2.5 14B, aynı bağlamla
- **Soru:** "Küçük model + iyi arama yeterli mi?"
- **Seçimler** (kullanıcı kararları):
  - **Büyük model qwen2.5:14b** (Ollama, 4-bit, 9 GB).
    - Qwen3'ün daha büyük instruct sürümü (30B-A3B, 4-bit 19 GB) ne 16 GB'lık Mac'e ne de Colab'ın T4'üne (16 GB) sığıyor.
    - gemma3:12b hakem olduğu için cevap modeli olamazdı (self-preference, D39).
    - phi4 ağırlıklı olarak İngilizce.
  - **Ticari API ölçülmedi:** Proje ücretsiz kalıyor (CLAUDE.md, maliyet kuralı).
  - **vLLM benchmark'ı (Colab) ertelendi:** Colab'ın ücretsiz T4'üne bağlanılamadı ve notebook kaldırıldı.
    - Önceki denemelerdeki hatanın kök nedeni bulundu: vLLM 0.31–0.34 GPU'da açılırken `cutlass` modülünü import ediyor.
    - Modül kurulu ama `.pth` dosyasıyla yalnızca Python açılırken bulunabiliyor. Kurulumdan önce açılmış notebook oturumu onu görmüyor.
    - T4'te FlashAttention 2 yok; Triton attention seçilmeli.
- **Deney tasarımı: tek değişken cevap modeli.**
  - Çeviri modeli `TRANSLATE_MODEL` ile ayrıldı ve karşılaştırmada hep qwen3:4b. Böylece arama ve bağlam iki modelde aynı.
  - Doğrulandı: 49 sorunun 49'unda bağlamdaki 5 chunk birebir aynı.
- **Doğruluk** (hybrid_en, 18 makale, hakem gemma3:12b, answer accuracy ≥ 0,5):

| | qwen3:4b-instruct | qwen2.5:14b |
|---|---|---|
| Doğru cevap (hakem) | 29/41 | 34/41 |
| Doğru cevap (hakem + elle düzeltme) | 29/41 | **33/41** |
| Ortalama answer accuracy | 0,470 | 0,561 |
| Tablo | 3/10 | **8/10** |
| Çıkarım (`inference`) | 6/11 | **11/11** |
| Karşılaştırma | 7/8 | 8/8 |
| Şekil | 4/8 | 5/8 |
| Tek sayfa | **15/15** | 13/15 |
| `paraphrase` / `term` | 13/14 · 10/16 | 13/14 · 10/16 |
| Doğru ret | 8/8 | 8/8 |

- **Elle kontrol (değişen cevaplar okundu):**
  - q31 doğru. q45 ve q25 kısmen doğru.
  - **q33'te hakem yanıldı:** 14B "BM25'te 7,3 puan artış" dedi, doğrusu 4,4. Hakem 0,5 verdi; sayıların doğruluğunda cömert (D40'taki kısmen doğru cevaplarla benzer).
  - **q02'de 14B çöktü:** Cevap ortasında Çinceye geçip konuyla ilgisiz bir metin (telif hakkı) uyduruyor. 4B doğru cevaplamıştı. 4B'de de tek bir Çince kelime görülmüştü (D38); 14B'de cevabın tamamı bozuluyor. Kullanıcıya bu, "Dokümanda bulamadım"dan çok daha zararlı. G2 (çıktı doğrulama) için somut örnek.
- **Yorum:**
  - **Arama iyi olunca küçük model tek sayfa ve anlamca sorulan sorularda yetiyor** (15/15, 13/14; 14B daha iyi değil).
  - **Tablo okuma ve çıkarımda yetmiyor:** Aynı tablo satırları önündeyken 14B 8/10, 4B 3/10. D36 ve D38'deki "darboğaz LLM'in tablo okuması" teşhisi doğrulandı.
- **Hız** (`eval.llm_speed`: 49 gerçek prompt, yalnızca cevap üretimi, tek tek; Apple M4, 16 GB):

| | qwen3:4b | qwen2.5:14b |
|---|---|---|
| Gecikme p50 / p95 | 7,1 / 17,5 sn | 32,8 / 49,4 sn (**geçersiz:** ağır takas) |
| Ölçüm sırasında takas (diskten okunan sayfa) | 51 bin (~0,8 GB) | 477 bin (~7,5 GB) |
| Cevap yazma hızı (Ollama API, tek prompt) | 22,8 token/sn | 7,1 token/sn |
| Bellekte (Ollama) | 3,2 GB | 9 GB |
| Ücret | yok (yerel) | yok (yerel) |

- **Ölçüm ortamı dersleri:**
  1. **Docker Desktop, konteynerler dursa bile ayrılan belleği (8 GB) sabit tutuyor** ("wired"; süreç listesinde görünmüyor). Açıkken 4B bile takasa düştü. Hız ölçümleri Docker kapalıyken yapıldı. Öneri: Docker Desktop'ın bellek sınırı 8'den 6 GB'a.
  2. **Takasla ölçülen gecikme geçersiz.** `eval.llm_speed` artık ölçüm sırasındaki takas sayfalarını sonuçla birlikte yazıyor; iki kirli ölçüm sonuçlardan çıkarıldı.
  3. **Canlı çeviri + 14B cevap modeli, Ollama'yı her soruda iki modeli değiştirmeye zorladı:** İkisi belleğe birlikte sığmıyor; her soruda 9 GB'lık model diskten yeniden yüklendi. Bu yüzden cevap eval'i ~1 saat sürdü (doğruluk etkilenmedi). `eval.run --answers --stored-translations` eklendi: kayıtlı çeviriler, bellekte yalnızca cevap modeli.
  4. 4B'de gecikmenin çoğu muhtemelen prompt işleme (~1100 token; cevap yazma 53 token için ~2,3 sn). Ama önbelleğe takılmayan bir prefill ölçümü henüz yapılmadı.
- **Karar:**
  - Bu bilgisayarda varsayılan **qwen3:4b-instruct kalıyor:** 14B bellek yüzünden pratik değil (Docker'la birlikte sığmıyor, ~3 kat yavaş cevap yazma, q02'deki gibi çöküşler).
  - Daha güçlü donanımda (GPU sunucusu, `gpu` profili) büyük model, kod değişmeden yalnızca `LLM_MODEL` ile kullanılabilir.
  - Tablo ve çıkarım sorularını küçük modelle iyileştirmenin yolları: tablo okuma aracı (G1, LangGraph), tabloları satır satır metne çevirmek (D36).
- **Sınırlar:** 41 soru, tek koşu, tek hakem (hakem sayılarda cömert, q33). Hız ölçümleri tek bilgisayarda; vLLM ve GPU ölçülmedi.

### D49. OCR kapsamdan çıkarıldı
- **Durum:** CLAUDE.md'nin ilk sürümü taranmış sayfalar için OCR istiyordu. Derlemdeki 18 makalenin hepsi dijital PDF (arXiv): metin katmanı var, OCR'a gerek yok.
- **Karar (kullanıcı):** OCR temel sürümden çıkarıldı.
- **Neden:**
  - Açık lisanslı (CC BY / CC0), taranmış ve konuya uygun bir makale bulmak zor. Bulunsa bile tek belgeyle ölçülen OCR kalitesi anlamlı bir sonuç vermezdi.
  - Ölçülemeyen bir özellik eklemek projenin "her sayı ölçümden gelir" kuralına ters.
- **Kodda ne var:** `ingest/parse.py` Docling'i varsayılan ayarla çalıştırıyor. O ayarda OCR açık (`PdfPipelineOptions().do_ocr` → `True`, kurulu sürümde kontrol edildi). Yani görsel olarak gömülü metin alanları OCR'dan geçebiliyor. Ama bunun kalitesi test edilmedi ve ölçülmedi; "taranmış belgeyi destekliyor" denmez.
- **Gerekirse:** Taranmış sayfalı, açık lisanslı bir belge ile bir eval sorusu eklenir ve OCR kalitesi ölçülür. Chunking ve arama değişmez.

### D50. Aramayı MCP sunucusu olarak dışa açmak (G3)
- **Bağlam:** Genişletilmiş sürüm için daha büyük "araştırma ajanı" planları değerlendirildi: dış makale indirme, insan onayı, checkpointer, çok araçlı ajan. Projeye göre fazla karmaşık bulundu. Sade plan: önce MCP sunucusu (bu not), sonra küçük bir LangGraph akışı (G1).
- **MCP nedir?** Model Context Protocol, bir LLM uygulamasının dış araçları ortak bir protokolle (JSON-RPC) kullanmasını sağlar. İki taraf vardır:
  - **İstemci (host):** LLM'i olan uygulama: bir ajan, IDE, masaüstü sohbet uygulaması ya da MCP Inspector.
  - **Sunucu:** Araçları olan program; LLM'i yoktur. Araçlarını (ad, açıklama, argümanların JSON Schema'sı) listeler, çağrılınca çalıştırır.
  - Akış: istemci araç listesini modele verir → model "şu aracı şu argümanla çağır" der → istemci sunucuya iletir → sonuç modele döner → cevabı model yazar.
  - Sunucu üç tür şey sunabilir: **tool** (model çağırır), **resource** (okunabilir veri), **prompt** (hazır şablon).
- **Ne açıldı:**
  - `search(question, k)`: `app.ask`'taki hattın cevap adımı hariç tamamı (truecase → TR→EN çeviri → hibrit arama). Kaynak etiketli chunk'lar döner.
  - `papers://list`: derlemdeki makaleler.
- **Neden sunucuda cevap üreten LLM yok:** Cevabı zaten istemcinin modeli yazıyor. Sunucu ikinci bir model çalıştırsaydı hem yavaşlardı hem de istemcinin kaynak gösterme biçimini bizim prompt'umuz belirlerdi. Tek LLM çağrısı, BM25'in ihtiyaç duyduğu sorgu çevirisi.
- **Neden stdio:** Yerel bir araç için en basit taşıma. İstemci sunucuyu alt süreç olarak başlatır; port, kimlik doğrulama ve ağ ayarı gerekmez. Uzak kullanım için aynı kod `mcp.run(transport="streamable-http")` ile HTTP'den sunulabilir (denenmedi).
- **Kod tekrarı kaldırıldı:** Retriever ve çevirici kurulumu CLI'da (`app.ask`) ve API'de (`app.api`) ayrı ayrı yazılmıştı. MCP üçüncü kopya olmasın diye:
  - `build_components(settings)` ayarlardan (retriever, çevirici) kurar.
  - `build_search_chain` zincirin arama yarısıdır; `build_chain` ona cevap adımını ekler.
  - Davranış değişmedi; mevcut testler geçti.
- **SDK sürümü (doğrulandı, `mcp` 2.3.0):** Eski öğreticilerdeki `FastMCP` sınıfının yerini `from mcp.server import MCPServer` almış; dekoratörler aynı (`@mcp.tool()`, `@mcp.resource()`). Araç şeması tip ipuçlarından ve `pydantic.Field` sınırlarından üretiliyor: `k` 1–10 arası, soru boş olamaz. Sınır dışı çağrı hata döner, testte var.
- **Kaynak kodda kontrol edilen davranışlar:**
  - stdio modunda SDK stdout'u protokole ayırıyor ve başka yazıları (bizim `print`'ler) stderr'e yönlendiriyor. Protokol bozulmuyor.
  - Senkron araç fonksiyonları ayrı bir thread'de çalışıyor (`anyio.to_thread`); uzun bir arama sunucuyu kilitlemiyor.
  - SDK kök logger'ı varsayılan olarak INFO'ya ayarlıyor. Qdrant, Ollama ve Hugging Face'e giden her HTTP isteği log'a düşüyordu; `log_level="WARNING"` yapıldı.
  - `mcp dev app/mcp_server.py` dosyayı yoluyla yüklüyor ve `app` paketi bulunamıyor (denendi: `ModuleNotFoundError`). Inspector doğrudan `npx @modelcontextprotocol/inspector uv run python -m app.mcp_server` ile açılıyor.
- **Ağır yükleme ertelendi:** Embedding modeli sunucu açılırken değil ilk aramada yükleniyor. İstemci bağlanıp araçları listelediğinde bekletilmiyor.
- **Ölçüm (Apple M4, multilingual-e5-small, qwen3:4b-instruct çeviri):**
  - stdio bağlantısı 0,5 sn.
  - İlk arama ~12–13 sn (model yükleme dahil), sonraki aramalar 0,7–0,8 sn.
  - Tek ölçüm, gösterge niteliğinde.
- **Test:**
  - `tests/test_mcp_server.py`: gerçek MCP `Client`'ı sunucuya aynı süreçte bağlanıyor; retriever ve çevirici sahte (Qdrant ve LLM yok, CI'da çalışır).
  - Elle: gerçek stdio alt süreci ve Inspector CLI ile `search` çağrıları kaynaklı chunk döndürdü.
- **Görülen bir çeviri sorunu (değiştirilmedi):** "QLoRA ve vLLM ... benzer bir fikri kullanıyor" sorusu "What is the idea they are using ..." diye çevrildi; makale adları İngilizce sorgudan düştü. Türkçe dense kolu adları taşıdığı için iki makaleden de chunk geldi. Bu, D32/D35'teki çeviri hatalarına benzer bir örnek; G1'deki makale başına arama için de not.
- **Claude Desktop ile uçtan uca (kullanıcı kararı, elle doğrulandı):**
  - Ayar: `claude_desktop_config.json` içinde `mcpServers`. `command` olarak `uv`'nin tam yolu, `--directory` ile proje klasörü.
  - İlk denemede sunucu görünmedi. Neden: uygulama ayar dosyasını yalnızca açılışta okuyor ve ayar, uygulama açıldıktan 13 sn sonra yazılmıştı (log: "no stdio servers connected"). ⌘Q ile kapatıp açınca bağlandı ("Connected to paper-assistant (1 tools)").
  - Soru: "QLoRA belleği nasıl azaltıyor?" Claude önce `papers://list`'i okudu, sonra `search`'ü kendi kararıyla çağırdı (embedding modeli o anda yüklendi; uygulamanın log'unda `tools/call` satırı görünmüyor, ama ekranda "paper-assistant: Search" araç çağrısı görünüyor: `docs/images/claude_desktop_mcp.png`).
  - Cevaptaki 10 sayısal/teknik iddianın hepsi etiketteki sayfanın chunk'ında bulundu (`data/chunks.jsonl` ile kontrol edildi; ör. 780 GB → 48 GB s.2, blok boyutu 64/256 s.5, sınırlama s.15).
  - Kusurlar: (1) Claude etikete bölüm adını da ekledi (`[qlora, s.2, §1 Introduction]`); bizim `check_citations` birebir eşleşme aradığı için bunu "uydurma" sayardı. (2) "Veritabanında başka makale bulunmadı" dedi; yanlış (18 makale var, yalnızca bu sorunun sonuçları QLoRA'dandı).
  - Gizlilik: soru ve dönen chunk'lar istemcinin model sağlayıcısına gider. Chunk'lar CC BY makalelerden.
- **Dürüst özet:** "Retrieval katmanını MCP sunucusu olarak dışa açtım; Claude Desktop bu aracı kullanarak kaynaklı cevap veriyor (elle doğrulandı); MCP Inspector ve otomatik testlerle test edildi." Buradaki cevap kalitesi Claude'un. README'deki ölçülmüş sonuçlar (qwen3:4b) ile karıştırılmaz; Claude Desktop ile ölçüm yapılmadı.

### D51. İlk 20 soruya kanıt; oracle bağlam deneyi: hatalar aramadan mı, modelden mi?
- **Soru (kullanıcı):** qwen3:4b'nin 29/41 sonucu modelden mi, aramadan mı kaynaklı?
- **Ön koşul: ilk 20 soruya kanıt eklendi.**
  - Elle doğrulanmış q01–q20'de alıntı yoktu (o zaman `evidence` alanı henüz yoktu, D35). Bu yüzden evidence recall yalnızca 25 soru üzerinden ölçülüyordu.
  - q01–q16: kaynak sayfanın ayrıştırılmış metninden birebir alıntılar. Tablo sorularında alıntı, tablonun Markdown satırı (ör. `| Ragas | 0.95 | 0.78 | 0.70 |`).
  - q17–q20: `absent_terms`. Zayıf nokta: q17'de (QLoRA eğitim maliyeti) "dollar" ve "$" kullanılamadı, makaledeki bir sohbet örneğinde geçiyor ("Lee ... charges $33"). Onun yerine "usd", "price", "cost of training". q20'de "1024" kullanılamadı (girdi uzunluğu olarak geçiyor).
  - **Kontrol betiği açığı kapandı:** `eval.check_evidence` yalnızca `verified: false` soruları kontrol ediyordu; elle doğrulanmış sorulara eklenen alıntılar kontrolsüz kalacaktı. Artık alıntısı olan her soru kontrol ediliyor. Sonuç: 49/49 geçti, iki chunk'a bölünmüş alıntı 0.
- **Evidence recall'un tabanı değişti (25 → 41 soru):**

| Retriever | 25 soru (2026-11-28) | 41 soru (2026-12-02) |
|---|---|---|
| Dense TR | 0,407 | 0,362 |
| BM25 EN | 0,353 | 0,370 |
| Dense TR + BM25 EN | 0,587 | 0,496 |
| **hybrid_en (varsayılan)** | 0,707 | **0,593** |

  - Sayfa düzeyindeki sayılar dört retriever'da birebir aynı çıktı (tekrarlanabilirlik).
  - Yeni 16 sorunun kendi ortalaması ~0,41: elle yazılmış ilk sorular chunk düzeyinde daha zor (q08, q09: doğru sayfa, yanlış chunk; D28).
  - Sıralama değişmedi; varsayılan retriever hâlâ en iyisi.
  - **CI kapısı** `--min-evidence5` 0,67 → 0,57. Kural aynı ("ölçülen değerden yaklaşık bir soru aşağıda", 1/41 ≈ 0,024). Ölçüt gevşetilmedi; tabanı genişledi. Değiştirilmeseydi CI kırmızı olurdu.
- **Oracle bağlam deneyi (`eval.run --answers --oracle`):**
  - Her sorunun kanıt alıntılarını içeren chunk'lar bağlamın **başına** konur, kalan yerler normal aramanın sonuçlarıyla 5'e tamamlanır.
  - Neden doldurma: yalnızca oracle chunk'ları verilseydi bağlam hem kısalır hem temizlenirdi; iki değişken birden değişirdi. Böylece tek fark "kanıt kesin olarak bağlamda".
  - Aynı model (qwen3:4b-instruct, sıcaklık 0), aynı prompt, canlı çeviri, aynı hakem (gemma3:12b, answer accuracy). "Dokümanda yok" soruları normal aramayla çalıştı: 8/8 doğru ret.
  - Tekrarlanabilirlik kontrolü: bağlamı baseline ile birebir aynı kalan 5 soruda cevaplar da birebir aynı çıktı.
- **Sonuç** (41 cevaplanabilir soru; answer accuracy ≥ 0,5):

| | Baseline (gerçek arama) | Oracle (kanıt bağlamda) |
|---|---|---|
| **Doğru** | 29/41 | **35/41** |
| Ortalama answer accuracy | 0,470 | 0,610 |
| Tek sayfa | 15/15 | 14/15 |
| Tablo | 3/10 | **7/10** |
| Şekil | 4/8 | **7/8** |
| Karşılaştırma | 7/8 | 7/8 |

- **Baseline'ın 12 yanlışının dökümü:**

| Neden | Sorular | Sayı |
|---|---|---|
| **Yalnızca arama:** kanıt bağlamda yoktu, verilince doğru | q08, q09, q12, q13, q25, q31, q36 | 7 |
| **Yalnızca model:** kanıt bağlamdaydı, yine yanlış | q32, q33, q45 | 3 |
| **İkisi:** kanıt yoktu, verilince de yanlış | q11, q15 | 2 |

  - Oracle ile doğruya dönen 7 cevap elle okundu, hepsi gerçekten doğru (q31'de fark yazılmamış, sayılar doğru).
  - q23 ters yöne döndü (0,5 → 0,25): iki cevap da özünde aynı ("Hayır", ama ~100B ölçek bulgusu eksik). Model hatası değil, hakemin sınır gürültüsü. Tek koşuda ±1 soru oynama bekleniyor.
- **Yorum:**
  - **Hataların çoğu aramadan.** Arama kusursuz olsa 4B model 29 → 35/41 olurdu. Karşılaştırma: aynı (gerçek) aramayla 14B model 33/41 (D48). Yani bu derlemde **aramayı iyileştirmek, modeli 3,5 kat büyütmekten daha fazla kazandırabilir**. Projenin "zorluk aramada" ilkesini sayıyla destekliyor. (Dikkat: 35/41 hakem sayısı, 33/41 hakem + bir elle düzeltme; ikisi de tek koşu.)
  - **Kalan model hatalarının 4/6'sı gereksiz ret:** q11, q15, q32, q45'te kanıt bağlamdayken model "Dokümanda bulamadım." diyor. 4B, prompt'taki "bağlamda yoksa reddet" kuralını fazla katı uyguluyor. Diğer ikisi (q23, q33) yanlış okuma/hesap.
  - **Tablo darboğazı ikiye bölünüyor:** 3/10 → 7/10'luk kısım arama (gerekli satır gelmiyordu: q08, q09, q25, q31); kalan 3 tablo hatası (q32, q33, q45) model. D36'daki "darboğaz LLM'in tablo okuması" teşhisi yalnızca kısmen doğruymuş.
- **Bundan çıkan öncelikler:**
  1. Arama: tablo ve şekil chunk'larının doğru satıra/altyazıya ulaşması (tablo altyazı tekrarı, D36; şekil sorularında R@1 = 0).
  2. Model tarafında ölçülebilir küçük bir adım: gereksiz retleri azaltacak bir prompt değişikliği. Doğru ret oranı (8/8) bozulmamalı.
  3. G1 (LangGraph) bu bulguya göre şekillenir: ret gelince yeniden arama döngüsü, kanıt bağlamdayken gereksiz reddi düzeltemez (sorgu değil, model sorunu). Makale başına arama ise karşılaştırma sorularında (7/8 → 7/8, değişmedi) kazanç vaat etmiyor; q15'in sorunu iki tarafta da.
- **Sınırlar:** Tek koşu, tek hakem (gemma3:12b, sayılarda cömert olabilir). Oracle, kanıtı bağlamın başına koyuyor; "doğru chunk birinci sırada" da olası bir yardım (sıra etkisi ayrıca ölçülmedi). Kanıt alıntılarını ilk 20 soru için Claude seçti; elle doğrulanmış cevaplarla tutarlı ve betikle sayfada bulunduğu kontrol edildi.

### D52. Arama tarafı: reranker yeniden ölçüldü, bağlam 5 → 8 denendi; varsayılanlar değişmedi
- **Bağlam:** D51'e göre 12 yanlışın 7'si arama kaynaklı. Önce teşhis, sonra en ucuz kaldıraçlar.
- **Teşhis** (kaçırılan kanıt chunk'ının sırası; birleşik liste ve her kol ayrı, kayıtlı çevirilerle):
  - q36, q25, q31, q12: birleşik listede **6.–10.** sırada. Bağlam 5'te kesildiği için modele ulaşmıyor.
  - q13 ve q11: **BM25'te 1.** sırada, ama iki dense kol bulamadığı için RRF'de 14. ve 28.'ye düşüyor. `hybrid_en`'de dense'in 3 oydan 2'si var (D32). q11'de ayrıca çeviri hatası ("deneme" → "trial").
  - q09: Tablo 13'ün (Recall@20) parçaları, aranan Tablo 2'nin (Recall@100) önüne geçiyor. q08: Self-RAG Tablo 2'nin neredeyse aynı parçaları (D36). q15: Ragas'ın faithfulness tanımı hiçbir kolda üst sıralarda değil (49.).
- **1. Reranker, 41 soruyla yeniden (hızlı eval, D33):**

| hybrid_en | ev_recall@1 | ev_recall@3 | ev_recall@5 | ev_recall@10 | Gecikme (ortanca) |
|---|---|---|---|---|---|
| Reranker yok | 0,159 | 0,337 | **0,593** | 0,715 | 48 ms |
| + ms-marco-MiniLM (EN) | 0,191 | 0,451 | 0,589 | 0,760 | 150 ms |
| + bge-reranker-v2-m3 | 0,297 | 0,541 | 0,598 | 0,756 | 2,7 sn |

  - Reranker kanıtı ilk 5'in **içinde** yukarı taşıyor (@1, @3), ama ilk 5'e yeni kanıt sokmuyor (@5 aynı). Karar değişmedi: varsayılan kapalı.
- **2. Bağlam 5 → 8 (`CONTEXT_K`, artık ayar):** Evidence recall @5'te 0,593, @10'da 0,715; kanıtların bir kısmı 6–10. sırada bekliyor. Cevap eval'i ve hakem (gemma3:12b, answer accuracy):

| qwen3:4b-instruct, hybrid_en | 5 chunk | 8 chunk |
|---|---|---|
| Doğru (≥ 0,5) | 29/41 | 30/41 |
| Ortalama answer accuracy | 0,470 | 0,506 |
| Tablo / şekil / karşılaştırma / tek sayfa | 3/10 · 4/8 · 7/8 · 15/15 | 4/10 · 6/8 · 6/8 · 14/15 |
| Doğru ret | 8/8 | 8/8 |
| Uydurma kaynak etiketi | 0 | 2 (q28, q42) |
| Gecikme ortanca | 9,9 sn | 11,4 sn |

  - Kazanılan: q12, q31, q36 (kanıt artık bağlamda). Kaybedilen: q39 (daha uzun bağlamda reddetti), q23 (hakem sınır gürültüsü, D51'de de aynı soru oynamıştı).
  - **Net +1, tek koşunun gürültü payı (±1) içinde.** Bedeli: ~%15 gecikme, 2 bozuk kaynak etiketi (q28 `[ares, s.1]` bölümsüz; daha çok etiket, daha çok karışıklık).
  - **Asıl bulgu:** 8 chunk'la kanıtı tamamen bağlamda olduğu halde reddedilen sorular arttı: q25 (2/2), q45 (2/2), q32 (1/1), q39 (2/3). Arama kanıtı getirse bile 4B'nin gereksiz reddi (D51) kazancı yiyor.
- **Karar:** `CONTEXT_K` 5'te kalıyor. 8, ölçülebilir bir kazanç göstermedi.
- **Sonraki adım:** Darboğaz artık açıkça modelin gereksiz reddi. Bağlamı büyütmek veya yeniden sıralamak, bu düzelmeden kazanç getirmiyor. Önce ret davranışı için ölçülen bir prompt değişikliği; sonra (gerekirse) RRF'de BM25'in ağırlığı (q13, q11) ve tablo chunk yapısı (q08, q09).
- **Sınırlar:** Tek koşu, tek hakem; 8 dışında bir değer (6, 7) denenmedi.

### D53. Gereksiz ret için prompt v2: kazanç yok, v1 kalıyor
- **Bağlam:** D51 ve D52'ye göre kalan model hatalarının çoğu gereksiz ret: kanıt bağlamdayken 4B "Dokümanda bulamadım." diyor. Hipotez: prompt'taki "yalnızca bağlamda **yazan** bilgiler" (kural 1) ve "bağlam cevabı içermiyorsa reddet" (kural 3) birlikte, "cevap hazır yazmıyorsa reddet" diye okunuyor. Reddedilen soruların çoğu cevabı türetmeyi gerektiriyordu: fark (q25, q45), oran (q32), iki parçayı birleştirme (q15, q39).
- **Değişiklik (v2, `app/ask.py` `SYSTEM_PROMPT_V2`):**
  - Parçaları birleştirmeye ve bağlamdaki sayılarla basit hesap (fark, oran) yapmaya açık izin; kullanılan sayılar gösterilir.
  - Markdown tablolarda değer satır ve sütun başlığına göre okunur.
  - Ret yalnızca "cevap için gereken bilgiler" bağlamda yoksa; türetilebilen bilgi bağlamda sayılır.
  - Kısmi cevap kuralı bilerek eklenmedi: iki değişiklik aynı anda ölçülürse hangisinin etkilediği ayrılamaz.
  - `PROMPT_VERSION` ayarı (`v1` | `v2`, varsayılan `v1`); sonuç dosyası adına `_promptv2` eklenir.
- **Ölçüm** (qwen3:4b-instruct, hybrid_en, 5 chunk; hakem gemma3:12b, answer accuracy ≥ 0,5; M4 MacBook Air, Ollama):

| | v1 | v2 |
|---|---|---|
| Doğru | 29/41 | 29/41 |
| Ortalama answer accuracy | 0,470 | 0,494 |
| Tablo / şekil / karşılaştırma / tek sayfa | 3/10 · 4/8 · 7/8 · 15/15 | 4/10 · 4/8 · 6/8 · 15/15 |
| Doğru ret ("dokümanda yok") | 8/8 | 8/8 |
| Cevaplanabilir sorularda ret | 11 | 10 (+2 kısmi) |
| Uydurma kaynak etiketi | 0 | 1 (q33) |
| Gecikme ortanca | 9,9 sn | 9,8 sn |

  - Yer değiştiren: q32 düzeldi (0 → 0,75), q39 bozuldu (0,5 → 0, artık ret).
  - q32'nin "düzelmesi" zayıf: cevap önce yanlış bir hesapla ("0,61 kat") başlıyor, sonra doğru sonuca (1,83 kat) dönüyor. Hakem son cevabı ödüllendirdi; kullanıcı ilk satırı okursa yanlış sayıyı alır.
  - **Hedeflenen q25 ve q45 hâlâ ret.** q45'te kanıt tablosu bağlamın ilk parçası ve temiz, yine ret.
- **Teşhis (asıl bulgu):**
  - Retler **ifade biçimine** bağlı. 11 `inference` sorusunun 5'i (q15, q25, q32, q39, q45) reddediliyor. Bu sorular tablodaki adları kullanmıyor: "en küçük model" = `mE5small`, "kelime eşleşmesine dayalı klasik yöntem" = `BM25`. Model sorunun ifadesini bağlamdaki ada bağlayamıyor.
  - **Aynı v1 prompt'uyla 14B (qwen2.5:14b, D48) bu beşinin hepsini cevaplıyor** (hakem 0,5–0,75; ör. q45: "mE5small ... BM25'i 21.5 nDCG@10 puanla geride bırakıyor"). Yani sorun prompt'un yazılışı değil, 4B'nin kapasitesi.
- **Karar:** Varsayılan v1 kalıyor. v2 ölçülebilir kazanç göstermedi (29 = 29, ±1 gürültü), bir uydurma etiket ve çelişkili bir cevap getirdi. v2 kodda karşılaştırma için duruyor.
- **Sonuç ve seçenekler:** 4B ile kalan hatalar artık iki gruba ayrılıyor: arama (q08, q09, q13, q11: kanıt bağlama girmiyor) ve küçük modelin ifade eşleştirme sınırı (inference soruları). İkincisi prompt'la değil, model seçimiyle (14B: daha doğru, daha yavaş, D48) veya eğitimle (LoRA, genişletilmiş kapsam) çözülür.
- **Sınırlar:** Tek koşu, tek hakem; tek bir prompt varyantı denendi. Sayılar için hakem cömert olabilir (q32).

### D54. RRF'de BM25 ağırlığı: artırmak kötüleştiriyor, 1 kalıyor
- **Bağlam:** D52 teşhisi: q13 ve q11'in kanıtı BM25'te 1. sırada, ama `hybrid_en`'de dense'in 3 oydan 2'si olduğu için birleşik listede 14. ve 28.'ye düşüyor. Hipotez: BM25 koluna daha fazla ağırlık vermek bu kanıtları ilk 5'e taşır.
- **Değişiklik:** `BM25_WEIGHT` ayarı (varsayılan 1); dense kollar 1, BM25 kolu `bm25_weight` ağırlık alır. RRF puanı: `Σ ağırlık / (60 + sıra)`. `EnsembleRetriever` ağırlıkları normalize etmeden bu formülle kullanıyor (langchain-classic kaynak kodundan doğrulandı). Hızlı eval: `--bm25-weight`; sonuç dosyası adına `_bm25w2` gibi eklenir.
  - Eski eşit ağırlıklar (1/3) ile yeni 1'ler aynı sıralamayı verir (yalnızca oran önemli). Doğrulandı: w=1 koşusu 12-02 baseline'ıyla aynı sayıları verdi.
- **Ölçüm** (hızlı eval, 41 soru, kayıtlı çeviriler, depth 20, multilingual-e5-small; M4 MacBook Air):

| BM25 ağırlığı | ev_recall@1 | ev_recall@3 | ev_recall@5 | ev_recall@10 | Sayfa R@5 | MRR |
|---|---|---|---|---|---|---|
| **1 (şu an)** | 0,159 | 0,337 | **0,593** | 0,715 | 0,780 | 0,539 |
| 1,5 | 0,159 | 0,329 | 0,520 | 0,724 | 0,768 | 0,534 |
| 2 | 0,175 | 0,329 | 0,520 | 0,699 | 0,793 | 0,547 |
| 3 | 0,199 | 0,289 | 0,480 | 0,646 | 0,793 | 0,575 |

  - w=2'de kazanılan: q11. Kaybedilen: q05, q26, q37, q44. w=3'te ek olarak q03 ve q28 kayboluyor.
  - Sayfa düzeyi R@5 ve MRR hafifçe artıyor, ama modele ulaşan şey chunk; chunk düzeyindeki evidence recall@5 düşüyor.
- **Neden q13 w=3'te bile gelmiyor:** Ağırlık yalnızca kanıtı değil, BM25 listesindeki her chunk'ı yükseltiyor. w=3'te 1. sıraya `qlora-0034` çıkıyor: BM25'te 2. ve iki dense listede de var (3/62 + dense puanları > 3/61). RRF birden fazla kolun bulduğu chunk'ı ödüllendirir; ağırlık ne olursa olsun, yalnızca BM25'in bulduğu bir chunk üç kolun ortak adayını genellikle yenemez. q13'ün gerçek sorunu: dense iki dilde de şekil chunk'ını (`qlora-0010`) bulmuyor.
- **Karar:** `BM25_WEIGHT` 1'de kalıyor. Cevap eval'i çalıştırılmadı: retrieval kötüleştiği için gerek yok.
- **Ders:** Tek tek sorulara bakarak kurulan hipotez (q13, q11) toplamda tersine çalıştı. Dense'in 2 oyu, BM25'in kaçırdığı eş anlamlı ifadeleri (paraphrase) kurtarıyor; o soruları kaybettik.
- **Sınırlar:** Yalnızca 1–3 arası 4 değer; 1'den küçük değer denenmedi (dense'in ağırlığı artar: `dense_tr_en` zaten ölçülmüş, D46).

### D55. G1 ön ölçümü: makale başına arama karşılaştırma sorularını iyileştirmiyor
- **Bağlam:** Sade plandaki G1 grafı, karşılaştırma sorularını bir LLM router ile makalelere ayırıp her makalede ayrı arama yapacaktı. Gerekçe: karşılaştırma en zayıf tür (evidence recall@5 0,417, 8 soru) ve bazı sorularda ilk 5 tek makaleyle doluyor (q28: 5/5 ares, q29: 5/5 self_consistency, q46: 5/5 reflexion). Grafı kurmadan önce **üst sınır** ölçüldü: router yerine eval setindeki doğru makaleler verildi (oracle router). Router mükemmel olsa bile kazanç yoksa graf gereksiz.
- **Ölçüm** (8 karşılaştırma sorusu, kayıtlı çeviriler, hybrid_en; tek seferlik betik, LLM: qwen3:4b-instruct, M4 MacBook Air):

| Yöntem | evidence recall@5 |
|---|---|
| Baseline (hybrid_en, ilk 5) | **0,417** |
| Makale başına süzme: birleşik sıralamadan her makalenin chunk'ları, sırayla (A1, B1, A2, …) | 0,375 |
| Alt sorgu: LLM her makale için ayrı İngilizce sorgu yazar, her makalede ayrı arama | 0,292 |

- **Neden işe yaramıyor:**
  - Kanıt kendi makalesinin içinde bile üst sıralarda değil: q14 `e5` 18., q15 `ragas` 14., q39 `contriever` 33., q47 `vllm` 37. sırada. Makale filtresi doğru makaleyi seçiyor, ama o makalenin içinde yanlış sorguyla arıyor.
  - Bütün soru tek sorgu olarak her iki tarafın terimlerini birlikte taşıyor; kanıt cümleleri ise başka kelimelerle yazılmış (Contriever: "samples independently two spans from a document").
  - 4B'nin alt sorguları genel kalıyor ve sık sık makale başlığını sorguya kopyalıyor (q16, q46, q47); başlık kelimeleri her chunk'la eşleşip sıralamayı bozuyor.
- **Karar:** G1'deki `route` + makale başına arama yapılmıyor. Router'ın kendisi ölçülmeden, üst sınırı baseline'ın altında kaldığı için elendi.
- **Ders:** Pahalı bir bileşen (LLM router, graf) kurmadan önce onun mükemmel çalıştığı durumu (oracle) ölçmek, kazanç olup olmadığını ucuza gösteriyor. D51'deki oracle bağlam deneyiyle aynı yöntem.
- **Sınırlar:** 8 soru, tek koşu, tek bir alt sorgu prompt'u. Daha güçlü bir modelin yazacağı alt sorgular denenmedi.

### D56. LangGraph: ret gelince ek bağlamla bir kez daha dene (G1)
- **Bağlam:** D55 makale başına aramayı eledi. Ölçümlerden kalan, hedeflenebilir zayıflık: q12, q31, q36'nın kanıtı birleşik listede 6.–10. sırada (D52). Bağlamı herkese 8 yapmak bunları kazandırdı, ama bütün sorularda gecikme ve 2 uydurma etiket getirdi. Fikir: ek bağlamı yalnızca model reddettiğinde vermek.
- **LangGraph nedir:** Akışı bir graf olarak tanımlar.
  - **State:** Düğümlerin okuduğu ortak sözlük (`TypedDict`). Her düğüm yalnızca değiştirdiği anahtarları döndürür, LangGraph bunları state'e birleştirir.
  - **Node:** Sıradan bir fonksiyon.
  - **Edge:** Sırayı sabitler. **Koşullu edge:** state'e bakan bir fonksiyon sonraki düğümü seçer; döngüler bununla kurulur.
  - `compile()` grafı bir LangChain Runnable'a çevirir (`invoke`, Langfuse callback'leri aynen çalışır).
- **Graf (`app/graph.py`):**

```
START → retrieve (ilk 10 chunk) → answer (ilk 5 ile) → tam ret ve 1. deneme? ─ hayır → END
                                      ▲                         │ evet
                                      └── expand (10 chunk) ◄───┘
```

  - Arama ve cevap üretimi `app/ask.py`'deki kodun aynısı (`build_search_chain`, `build_generate`); baseline'dan tek fark akış.
  - İlk denemenin bağlamı baseline'la birebir aynı: k=10 listesinin ilk 5'i, k=5 listesiyle aynı (aynı derinlikte birleşik sıralama).
  - **Karar deterministik** (`answer_kind`), LLM'e bırakılmadı. Yeni sorgu yazılmıyor: 4B'nin yazdığı sorgular aramayı kötüleştirdi (D55).
  - En fazla bir ek deneme (`attempts == 1` şartı, testli). Kısmi cevaplar tekrar denenmez.
- **Neden serbest ajan değil:** 4B'nin araç çağırma güvenilirliği ölçülmedi; deterministik dallanma test edilebilir ve eval'de tekrarlanabilir. Graf, "ne zaman daha fazla bağlam" kararını ucuz bir kuralla veriyor.
- **Ölçüm** (49 soru; qwen3:4b-instruct, hybrid_en, 5 → 10 chunk, prompt v1; hakem gemma3:12b, answer accuracy ≥ 0,5; M4 MacBook Air, Ollama):

| | Baseline (zincir) | Graf |
|---|---|---|
| **Doğru** | 29/41 | **32/41** |
| Ortalama answer accuracy | 0,470 | 0,518 |
| Tablo / şekil / karşılaştırma / tek sayfa | 3/10 · 4/8 · 7/8 · 15/15 | 4/10 · 6/8 · 7/8 · 15/15 |
| Doğru ret ("dokümanda yok") | 8/8 | 8/8 |
| Uydurma kaynak etiketi | 0 | 0 |
| İkinci denemeye giren | – | 19/49 (11 cevaplanabilir + 8 "dokümanda yok") |
| Gecikme ortanca / p95 | 9,9 / 22,4 sn | 12,0 / 29,8 sn |

  - **Kazanılan:** q12 (0 → 0,75), q36 (0 → 0,5), q31 (0 → 0,5). **Kaybedilen: yok.** İlk denemede cevaplanan 30 sorunun türü 30/30 baseline'la aynı.
  - D52'deki 8 chunk denemesinden farkı: orada +3 / −2 ve 2 uydurma etiket vardı; burada ek bağlam yalnızca ret gelen sorulara veriliyor ve diğer sorular hiç değişmiyor.
  - **Elle okuma:** q12 ve q36 gerçekten doğru. q31'de sayı bozuk ("55g", doğrusu %56,5); hakem eşikte (0,5) saydı. q11 ikinci denemede cevap verdi ama yanlış (şekildeki "No Retrieval" örneğinin tersini söylüyor; hakem de 0,25). Temkinli sayım: **+2 kesin, +1 sınırda.**
  - "Dokümanda yok" sorularının 8'i de ikinci denemeye girdi ve 10 chunk'la da reddedildi: ek bağlam uydurmaya yol açmadı.
  - İkinci denemede de reddedilen cevaplanabilir sorular: q08, q09, q13, q15 (kanıt ilk 10'da yok) ve q25, q32, q45 (kanıt bağlamda, 4B'nin sınırı, D53).
- **Bedel:** İkinci deneme, ret gelen sorularda bir LLM çağrısı daha (ortanca ~14 sn). Gecikme karşılaştırması farklı günlerin koşuları arasında; aynı ilk denemeyi alan 30 soruda bile ortancalar farklı (9,8 vs 12,9 sn), yani makine durumu da oynuyor. Ret başına ek maliyet kesin, toplam ortancadaki fark yaklaşık.
- **Karar:** Graf ölçülmüş bir kazanç getiriyor (+3, kayıp yok, doğru ret ve uydurma etiket değişmedi). Eval'de `--graph` ile kullanılabilir, CLI: `uv run python -m app.graph`. API ve arayüzün varsayılanı olup olmayacağı ayrı karar.
- **Sınırlar:** Tek koşu, tek hakem; q31 eşikte. Ek bağlam sabit 10; başka değer denenmedi.
- **Varsayılan yapıldı (aynı gün):** `ANSWER_FLOW` ayarı (`graph` | `chain`, varsayılan `graph`). CLI (`app.ask`), API ve cevap eval'i aynı ayarı izler (`app.graph.build_answerer`). Eval'deki `--graph` bayrağı kaldırıldı: hızlı eval'in `RETRIEVER`'ı ölçmesi gibi, cevap eval'i de sistemin kullandığı akışı ölçer. Eski (zincir) sonuçlarla karşılaştırma ve `--oracle` için `ANSWER_FLOW=chain`.
  - API cevabına `attempts` alanı eklendi (2: ikinci denemeden gelen cevap); arayüz bunu bir notla gösteriyor. API'de elle deneme (q36): `attempts: 2`, 10 kaynak, doğru cevap, 25 sn.
  - Gerekçe: ölçülmüş kazanç (+3, kayıp yok), doğru ret ve uydurma etiket değişmedi; bedel yalnızca ret gelen sorularda ek bir LLM çağrısı.

### D57. Bölünen tablolar: parçalarda yalnızca altyazı başlığı, dolgu sıkıştırıldı
- **Bağlam:** q08 ve q09'un kanıtı hiçbir arama kolunda üst sıralarda değildi (q08: 14.–32. sıra). Self-RAG Tablo 2 **22 parçaya** bölünmüştü ve her parçada **tek satır** vardı.
  - e5 tokenizer'ıyla ölçüm (`self_rag-0042`): altyazı 145, başlık satırı 155, ayraç 56, veri satırı 50 token. Parçanın ~%90'ı tekrarlanan metin; 22 embedding neredeyse aynı.
  - Tire ve boşluk dolgusu tahmin ettiğim kadar büyük değil: e5'in tokenizer'ı tire dizilerini birleştiriyor, sıkıştırma tablo token'larını yalnızca %6 azaltıyor. Asıl maliyet her parçada tekrarlanan tam altyazı.
  - Önceki kural altyazıyı yalnızca bütçenin yarısını (200 token) aşarsa kısaltıyordu (D24, ARES Tablo 1); 145 token'lık altyazı tam tekrarlanıyordu.
- **Değişiklik (`ingest/chunk.py`):**
  - Bölünen her tabloda parçalar altyazının yalnızca başlığını tekrarlar ("Table 2: Overall experiment results on six tasks."); tam altyazı bir kez, ayrı bir chunk olarak indekslenir. `short_caption` artık ilk cümleyi de tanıyor.
  - Tablo satırlarındaki dolgu sıkıştırılır (`compact_table`: `|------|` → `|---|`, çoklu boşluk → tek). Altyazı satırlarına dokunulmaz. Kanıt alıntıları boşluk normalize edilerek eşleştiği için eval seti etkilenmedi (`check_evidence`: 49/49, bölünmüş alıntı 0).
- **Sonuç (chunk'lar):** 1.734 → 1.676 chunk, tablo chunk'ı 412 → 354; Self-RAG Tablo 2: 22 → 8 parça.
  - Yan kazanç: 400 token'ı aşan chunk 36 → 4. Önceden 4 ARES tablo parçası `passage:` ön ekiyle 512'yi aşıyor ve embedding modelinde **sessizce kesiliyordu** (545 token'a kadar); artık en büyüğü 485, kesilen yok.
- **Ölçüm 1 — arama** (hızlı eval, 41 soru, kayıtlı çeviriler, depth 20, multilingual-e5-small, M4):

| hybrid_en | Önce (1.734 chunk) | Sonra (1.676 chunk) |
|---|---|---|
| Evidence recall@5 | 0,593 | **0,642** |
| Evidence recall@10 | 0,715 | 0,740 |
| Sayfa Recall@5 / MRR | 0,780 / 0,539 | 0,829 / 0,543 |
| Tablo / şekil (ev@5) | 0,65 / 0,38 | 0,75 / 0,50 |

  - Kazanılan: q08 (0/2 → 1/2), q31, q36. Kaybedilen: q25 (1/2 → 0/2).
  - Diğer retriever'lar da yeniden ölçüldü (README tablosu); sıralama değişmedi, varsayılan en iyi.
- **Ölçüm 2 — cevaplar** (graf, qwen3:4b-instruct; hakem gemma3:12b):
  - Hakem: 32/41 → 33/41; doğru ret 8/8, uydurma etiket 0, kayıp yok. İkinci denemeye giren 19 → 16.
  - **Elle okuma: kazanç yok.** Tek değişen q08: Ret-ChatGPT değeri doğru (50,8), Self-RAG 13B için 55,8 yerine 70,1 yazıyor. Hakem 0,5 verdi; sayılarda cömert (D53'teki q32 gibi). Kanıt artık bağlama giriyor, ama tabloyu doğru satır/sütundan okumak 4B'nin sınırı (D48, D53).
- **Karar:** Değişiklik kalıyor: arama açıkça iyileşti, hiçbir cevap kaybedilmedi, sessiz kesme ortadan kalktı. CI eşikleri yeni ölçüme göre yükseltildi: `--min-recall5 0.80`, `--min-evidence5 0.61` (yaklaşık bir soru aşağısı). CI chunk dosyası yeniden üretildi (`eval/ci_data.json`, tag `ci-data-29be0afff4c2`).
- **Not (dosya adları):** Yeni chunk'larla alınan sonuçların adı eskilerden yalnızca `_2` ekiyle ayrılıyor (aynı gün, aynı seçenekler); chunk sayısı dosyanın `corpus` alanında (1.676). Chunk sürümü dosya adına girmiyor; bu bir eksik.
- **Sınırlar:** Tek koşu. q09 hâlâ çözülmedi: Tablo 13'ün (Recall@20) parçaları Tablo 2'nin (Recall@100) önünde; bu ayrım altyazıda, başlıkta değil.

### D58. Güncel varsayılanın faithfulness ölçümü; hakem belirlenimci
- **Bağlam:** Faithfulness ve answer relevancy yalnızca 11-26'da, o zamanki varsayılan `dense_tr_bm25_en` ile ölçülmüştü (D39). D40'tan sonra kararlar doğruluğa göre verildiği ve faithfulness yerel hakemle ~1,5 saat sürdüğü için bütün koşular yalnızca `--metrics answer_accuracy` ile yapıldı. Bilinçli bir "ölçmeyelim" kararı değildi; bir eksikti. Bu arada varsayılan değişti: `hybrid_en` (D46), graf akışı (D56), yeni chunk'lar (D57). Güncel sistemin uydurma oranı bilinmiyordu; uydurma etiket sayısı (0) yalnızca etiketleri, iddiaların içeriğini değil kontrol ediyor.
- **Ölçüm:** `eval.full` üç ölçütle, D57'deki graf cevapları üzerinde (1.676 chunk, qwen3:4b-instruct, hakem gemma3:12b, M4 MacBook Air; 94 dk).

| | Değer |
|---|---|
| Faithfulness (35 cevap; retler puanlanmıyor) | **0,955** |
| Tablo / tek sayfa / karşılaştırma / şekil | 0,861 · 0,978 · 0,940 · 1,000 |
| Answer relevancy | 0,883 |
| Answer accuracy ≥ 0,5 | 33/41 (ortalama 0,537) |

  - Karşılaştırma için 11-26 ölçümü: faithfulness 0,910, relevancy 0,877 (30 cevap, farklı retriever, zincir, eski chunk'lar). Koşullar farklı; doğrudan karşılaştırma yaklaşık.
- **Faithfulness < 1 olan 5 cevap okundu:**
  - q08 (0,5): Self-RAG 13B için 55,8 yerine "70,1". Answer accuracy hakemi bunu 0,5 ile geçirmişti (D57); faithfulness yakaladı.
  - q14 (0,78): E5'in CCPairs'i "küçük bir görsel veri seti" olarak anlatılıyor; "görsel" bağlamda yok.
  - q39 (0,8): E5'in veri kaynağı Contriever'a da mal ediliyor (iki makaleyi karıştırma, D31'deki hata türü).
  - q44 (0,67): "ReAct, CoT'den daha iyi"; tabloda 27,4 < 29,4 (D38'den beri bilinen okuma hatası).
  - q02 (0,67): Cevap eksik ama yanlış değil; düşük puan kısmen hakemin katılığı.
  - Yani 5'in 4'ünde gerçekten bağlamda olmayan bir iddia var. **İki ölçüt birbirini tamamlıyor:** answer accuracy doğruluğu, faithfulness uydurmayı yakalıyor (q08 iki yönü de gösteriyor).
- **Hakem belirlenimci (yeni bulgu):** Aynı cevap dosyası iki kez puanlandı (D57'de yalnızca answer accuracy, burada üç ölçütle); 41 sorunun 41'inde answer accuracy birebir aynı (temperature 0).
  - **Düzeltme:** D51 ve D52'de q23'ün oynaması "hakemin sınır gürültüsü" diye yazılmıştı. Doğrusu: aynı girdiye hakem aynı puanı veriyor; ±1 soruluk oynama, cevap metni koşudan koşuya biraz değişince (ör. bağlam ya da çeviri farkı) eşik etrafında oluşuyor. "Tek koşuda ±1 soru" uyarısı geçerli, kaynağı farklı.
- **Karar:** README'lere güncel varsayılanın faithfulness ve relevancy sayıları yazıldı. Tam eval (üç ölçüt) bundan sonra varsayılan akış değişince çalıştırılır; ara denemelerde yalnızca answer accuracy yeterli.
- **Sınırlar:** Tek hakem; faithfulness yalnızca cevap veren 35 soruda. Hakem de yanılabiliyor (D39'daki q22).

### D59. Kod lisansı: MIT
- **Karar:** Kod MIT lisansıyla paylaşılıyor (`LICENSE`, `pyproject.toml`'da `license = "MIT"`). Telif satırı GitHub kullanıcı adıyla.
- **Neden:** Lisanssız bir public repo hukuken "tüm hakları saklı" sayılır: kod okunabilir ama yeniden kullanılamaz. MIT kısa ve izin verici; Python ekosisteminde en yaygını.
  - Alternatifler: Apache-2.0 (açık patent izni, uzun metin; bu proje için pratik fark yok), GPL-3.0 (türev işin de açık olmasını şart koşar; kullanımı caydırır).
  - Bağımlılıklarla uyumlu: kullanılan kütüphaneler izin verici lisanslı (Docling ve LangChain MIT, Qdrant istemcisi Apache-2.0). AGPL'li PyMuPDF zaten seçilmemişti (D16).
- **Makaleler kapsam dışı:** Lisans yalnızca kodu kapsar. Makaleler ve onlardan türetilen chunk dosyası CC BY 4.0 olarak kalır; atıflar `data/SOURCES.md`'de ve CI release'indeki `NOTICE.md`'de (D42). README'lerde bu ayrım açıkça yazıyor.
