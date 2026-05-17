# Finva — Ürün Bağlamı (Product Context)

> Bu dosya projenin "neden var olduğunu" açıklar. Her yeni geliştirici veya ajan bu dosyayı okuyarak ürünün amacını anlamalıdır.

---

## Neden Finva Var?

### Mevcut Araçların Yetersizliği

| Araç | Sorunu |
|------|--------|
| Mint / YNAB | Sabit kategoriler; özelleştirilemez; Türkiye bankalarıyla entegrasyon yok |
| Notion / Airtable | Esnek ama finansal zeka yok; hesaplama yapamaz; tavsiye üretemez |
| Excel | Güçlü ama statik; ajan yok; formül hatası riski; paylaşım zor |
| Banka uygulamaları | Sadece kendi ürünleri; karşılaştırma imkânı yok |

### Finva'nın Çözdüğü Problem

Kullanıcı finansal verisini **bir yerde tutabilmeli** ve bu veri üzerinde **yapay zeka ile konuşabilmeli**. Ama bu yapay zeka sohbet robotu değil — veritabanına bağlı, hesap yapabilen, proaktif uyarı üretebilen bir finansal danışman.

---

## İki Kullanıcı Kategorisi ve Neden İkiye Ayrıldı

### Bireysel
Borç yönetimi ve yatırım portföyü **aynı kişide** bulunur. Ahmet'in hem 3 kredisi hem de BIST+kripto portföyü var. Bunları ayrı uygulamalarda takip etmek anlamsız — Finva ikisini birleştiriyor.

**Modüller (seçilebilir):**
- Borç & Kredi Takibi
- Yatırım Portföyü
- Kişisel Bütçe

### Şirket
KOBİ finansı bireysel finanstan çok farklı: fatura, tahsilat, nakit akışı, personel, vergi. Bunların hepsi birbirine bağlı ve proaktif yönetim gerektiriyor.

**Modüller (seçilebilir):**
- Fatura & Tahsilat
- Nakit Akışı Projeksiyonu
- Personel & Maaş
- Sabit Giderler

---

## Kullanıcı Deneyimi Hedefi

1. **Kayıt → 3 dakikada kullanıma hazır**: Onboarding sırasında şablonlar otomatik kurulur, demo veriler yüklenir.
2. **Sıfır kod, sıfır formül**: Kullanıcı SQL bilmez, Excel formülü bilmez — sadece Türkçe konuşur.
3. **Güvenilir hesaplamalar**: LLM asla kafasından hesap yapmaz. Python araçları deterministik.
4. **Kontrol kullanıcıda**: Ajan veri değiştiremez — her zaman onay ister.

---

## Gelir Modeli (Hackathon Sonrası)

| Plan | Fiyat | Kapsam |
|------|-------|--------|
| Free | ₺0 | 2 tablo, 500 satır, ajan günlük 10 soru |
| Pro (Bireysel) | ₺99/ay | Sınırsız tablo, sınırsız ajan, tüm modüller |
| Business (Şirket) | ₺299/ay | Pro + takım erişimi, PDF rapor, API erişimi |

---

## Başarı Ölçütleri

- **Hackathon**: Finans kategorisinde ilk 3
- **3 ay**: 500 aktif kullanıcı, NPS > 40
- **1 yıl**: 5.000 ücretli kullanıcı, pozitif unit economics
