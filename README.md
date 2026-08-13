# Mars Expense OCR MVP

Bu proje, "Mars Expense" modülü için tasarlanan fiş/fatura OCR sisteminin **üretim seviyesi mimari kararlarını** kanıtlamak amacıyla yazılmış sıfır maliyetli bir MVP'dir.

## API Anahtarları ve Kurulum

MVP'nin çalışması için dış servislere bağlanmamız gerekiyor, ancak hepsi **ücretsiz kotalı** olarak kullanılacaktır. Aşağıdaki servislerden API anahtarı almanız gerekir:

1. **Google Gemini (Birincil Model):**
   - **Nereden alınır:** [Google AI Studio](https://aistudio.google.com/app/apikey)
   - **Maliyet:** Ücretsiz kota (Dakikada 15 istek). Kredi kartı istemez.
   - **Görev:** Fişi okuyup JSON şemasını çıkartmak.

2. **Groq veya OpenRouter (İkincil Model - İsteğe Bağlı/Faz 5'te):**
   - **Nereden alınır:** [Groq Cloud](https://console.groq.com/keys) veya [OpenRouter](https://openrouter.ai/keys)
   - **Maliyet:** Ücretsiz modeller mevcut (örn. Llama 3.2 Vision). Kredi kartı istemez.
   - **Görev:** Çapraz doğrulama için sadece genel tutarları okumak.

### Kurulum Adımları

1. Repoyu klonlayın.
2. Bağımlılıkları kurun:
   ```bash
   pip install fastapi uvicorn pydantic pyyaml python-multipart python-dotenv
   ```
3. `.env.example` dosyasını kopyalayarak `.env` dosyası oluşturun ve aldığınız API anahtarlarını içine yapıştırın:
   ```bash
   cp .env.example .env
   ```
4. Uygulamayı başlatın:
   ```bash
   python -m uvicorn app.main:app --reload
   ```

### Bilgisayarı Kapatıp Açtığınızda (Projeyi Tekrar Başlatma)

Eğer bilgisayarınızı kapatıp açarsanız, projeyi tekrar test etmek için şu 2 adımı uygulamanız yeterlidir:

1. VSCode'da bu projeyi açın ve üst menüden **Terminal -> New Terminal** diyerek terminali açın (veya komut satırından `cd d:/projects/ocr` dizinine gidin).
2. Sunucuyu başlatmak için şu komutu çalıştırın:
   ```bash
   python -m uvicorn app.main:app --reload
   ```
3. Ardından tarayıcınızdan **[http://localhost:8000](http://localhost:8000)** adresine giderek arayüze ulaşabilirsiniz.

## PRD Bölümleri ve Dosya Eşleşmeleri
- **Bölüm 4 (Ön İşleme):** `app/preprocess/`
- **Bölüm 5 (Tetikleyici):** `app/pipeline/trigger.py`
- **Bölüm 6 (Hakem Motoru):** `app/pipeline/referee.py`
- **Bölüm 12 (Tolerans):** `config.yaml`
- **Bölüm 14 (Veri Sözleşmesi):** `app/schema.py`
- **Bölüm 16 (Prompt):** `prompts/primary_v1.txt`

## MVP'de Atlanan (Prod'da Yapılacak) Şeyler
- Prompt caching (Ücretsiz API'de desteklenmiyor).
- KVKK 5 yıl veri saklama politikaları, RBAC.
- Çoklu fiş bölme (MVP'de yalnızca tespit + ret).
- Gerçek Logo ERP entegrasyonu (MVP'de mock).
- Kuyruk / DLQ (MVP'de SQLite statü kolonu ile yönetiliyor).
