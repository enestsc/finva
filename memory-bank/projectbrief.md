# Finva — Project Brief

> **Bu dosya Memory Bank'ın ana giriş noktasıdır. Her yeni ajan oturumunda ilk okunacak dosyadır.**

---

## Proje Kimliği

| Alan | Değer |
|------|-------|
| **Proje Adı** | Finva |
| **Tagline** | Ajan Destekli Finansal No-Code Çalışma Alanı |
| **Versiyon** | v1.0 (Hackathon MVP) |
| **Yarışma** | BTK Akademi & Google & Girişimcilik Vakfı — Hackathon 2026 |
| **Kategori** | Finans |
| **Durum** | Aktif Geliştirme — Phase 0 |
| **Son Güncelleme** | Mayıs 2026 |

---

## Vizyon

Finva, bireylerin ve şirketlerin finansal verilerini **kod yazmadan** yönetebilecekleri; bu veriler üzerinde **Gemini destekli AI ajanlarla** doğal dil kullanarak senaryo analizi, borç optimizasyonu, nakit akışı projeksiyonu ve proaktif finansal tavsiye alabilecekleri bir platformdur.

---

## Temel Farklılaşma

1. **Hazır Gelen Finans Zekası**: Kullanıcı kayıt olduğunda sıfırdan başlamaz. Kategorisine göre tablolar, izinler ve ajan görevleri otomatik kurulur.
2. **NocoBase Mantığıyla Özelleştirebilirlik**: Hazır şablonlar genişletilebilir — yeni tablo, kolon, ilişki eklenebilir.
3. **Veriye Hükmeden Ajan**: Ajan sohbet robotu değil; PostgreSQL'e bağlı, kullanıcı izinleriyle kısıtlı, Python araçlarıyla hesap yapan, proaktif uyarı üreten bir finansal danışmandır.
4. **Çok Katmanlı Ajan Mimarisi**: Gemini ana orkestratör, ihtiyaca göre GPT-4o-mini / Llama3 / Mistral sub-agent'ları çağırır.

---

## İki Ana Kullanıcı Kategorisi

### 🧑 Bireysel
Bireysel borç/kredi yönetimi **ve** yatırım portföyü takibi tek çatı altında.

**Alt modüller:**
- Kredi & Borç Takibi (konut, taşıt, ihtiyaç, kredi kartı)
- Yatırım Portföyü (hisse, kripto, döviz, altın, fon)
- Kişisel Bütçe & Gelir-Gider

### 🏢 Şirket
KOBİ ve girişimler için nakit akışı ve iş finansı yönetimi.

**Alt modüller:**
- Fatura & Tahsilat Yönetimi
- Nakit Akışı Projeksiyonu
- Personel & Maaş Yönetimi
- Sabit Gider Takibi
- İş Analitiği & Raporlama

---

## Kritik Kısıtlar

- Ajan **asla** başka kullanıcının verisine erişemez (Row-Level Security)
- Ajan veri **okuyabilir** ama değiştirmek için kullanıcı onayı gerekir (Human-in-the-Loop)
- Finansal matematik **her zaman** Python araçlarıyla yapılır — LLM kafasından hesap yapmaz
- Kullanıcı yeni tablo/kolon eklediğinde ajan system promptu **otomatik** güncellenir

---

## İlgili Memory Bank Dosyaları

| Dosya | İçerik |
|-------|--------|
| `productContext.md` | Problem tanımı, kullanıcı ihtiyaçları, pazar analizi |
| `systemPatterns.md` | Mimari kararlar, tasarım desenleri |
| `techContext.md` | Teknoloji yığını, kurulum, bağımlılıklar |
| `activeContext.md` | Şu anki odak, son kararlar, bekleyen işler |
| `progress.md` | Tamamlanan/devam eden/planlanmış görevler |
| `agents/orchestrator.md` | Gemini orkestratör ajan detayları |
| `agents/sql-agent.md` | SQL ajan detayları |
| `agents/math-agent.md` | Finansal matematik ajan detayları |
| `agents/portfolio-analyst.md` | Portföy analisti ajan |
| `agents/debt-optimizer.md` | Borç optimizatörü ajan |
| `agents/business-analyst.md` | İş/KOBİ analisti ajan |
| `agents/notification-agent.md` | Proaktif bildirim ajanı |
| `agents/schema-agent.md` | Şema güncelleme ajanı |
| `features/bireysel.md` | Bireysel modül detayları |
| `features/sirket.md` | Şirket modülü detayları |
| `features/platform.md` | Platform geneli özellikler |
| `database/schema.md` | Tam PostgreSQL şeması |
| `database/demo-data.md` | Demo verileri |
| `security/auth-security.md` | Auth & güvenlik mimarisi |
| `ui/user-flows.md` | Kullanıcı akışları ve wireframe notları |
| `phases/phase-0.md` | Temel altyapı fazı |
| `phases/phase-1.md` | Bireysel MVP fazı |
| `phases/phase-2.md` | Şirket MVP fazı |
| `phases/phase-3.md` | Ajan zekası fazı |
| `phases/phase-4.md` | Demo & final polish fazı |
