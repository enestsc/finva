# Phase 4: Demo Hazırlığı & Final Polish

**Süre:** 2-3 gün | **Durum:** 🔲 Planlandı

---

## Hedef
Jüri önünde etkileyici bir demo yapmak. Teknik derinliği görsel ve akışkan bir deneyimle sunmak.

---

## 4A: Demo Senaryosu Scripti

### Bireysel Kullanıcı Demosu (5 dakika)

```
SENARYO: Ahmet, yeni maaşına kavuştu ve finansal durumunu değerlendirmek istiyor.

1. [Giriş] Demo hesabıyla login → Dashboard açılır
   → "Hoş geldiniz, Ahmet! Bugün 3 kredi taksitiniz var." banner
   → Özet kartlar: ₺929K borç, ₺2.17M portföy, ₺1.184 tasarruf ⚠️

2. [Borç Analizi] Chat panelini aç
   → Yaz: "Bu ay 25.000 TL ekstra param var. Hangi krediyi erken kapatsam en iyi?"
   → Ajan: SQL çeker, Math agent çalışır, Avalanche vs Snowball karşılaştırır
   → Sonuç tablosu: "Garanti Konut'u seçerseniz ₺47.320 faiz tasarrufu, 18 ay erken kapanır"

3. [Amortisman] Garanti kredisine tıkla → Detay sayfası
   → Tam ödeme planı tablosu (120 satır)
   → Anapara/faiz dağılım grafiği

4. [Portföy] Yatırım sekmesine geç
   → Yaz: "BTC %20 düşerse portföyüm ne olur?"
   → Ajan: "Bitcoin pozisyonunuz ₺855.000 → ₺684.000 düşer. Toplam portföy etkisi: -%7.9"

5. [Özelleştirme] "+ Yeni Tablo" → "Kripto Borsalar" tablosu ekle
   → Hemen sonra sor: "Kripto borsalar tabloma veri ekle"
   → Ajan yeni tabloyu tanır! (Schema injection demosu)

6. [Onay Mekanizması]
   → Yaz: "EREGL pozisyonumu kapatıldı olarak işaretle"
   → Ajan: Kırmızı kart, onay ister
   → "Onayla" → işlem tamamlanır
```

### Şirket Kullanıcı Demosu (3 dakika)

```
SENARYO: Fatma, Haziran'daki nakit durumunu değerlendiriyor.

1. Şirket dashboard: Gecikmiş ₺216.240 kırmızı kart
2. Yaz: "Bu ay maaş ve vergileri ödeyebilir miyim?"
   → Ajan projeksiyon yapar, nakit açığı tespit eder
   → "15 Haziran'da ₺32.000 açık riski. Trendyol faturanızı takibe alın."
3. Yaz: "En çok gecikme yapan müşterim kim?"
   → Trendyol: 22 gün, ₺151.200
```

---

## 4B: UI Polish Listesi

- [ ] Yükleme skeleton'ları (tablolar, grafikler için)
- [ ] Boş durum görselleri (henüz veri yok ekranları)
- [ ] Başarı/hata toast bildirimleri
- [ ] Ajan "düşünüyor" animasyonu (3 nokta + spinner)
- [ ] Onay kartı animasyonu (slide-in)
- [ ] Dashboard responsive iyileştirmeleri
- [ ] Dark mode (opsiyonel ama jüriyi etkiler)
- [ ] Finva logo ve favicon

---

## 4C: Performans & Güvenilirlik

- [ ] Lighthouse skoru ≥ 90
- [ ] DB sorguları < 100ms (explain analyze ile kontrol)
- [ ] Ajan ilk token < 800ms
- [ ] Hata boundary'ler (sayfa crash etmemeli)
- [ ] WebSocket reconnect logic (bağlantı kopunca otomatik yeniden bağlan)

---

## 4D: Hackathon Sunum Materyalleri

- [ ] Finva PRD (bu proje — ✅ tamamlandı)
- [ ] Mimari diyagram (draw.io veya Excalidraw)
- [ ] Demo video (3-5 dakika — loom veya ekran kaydı)
- [ ] Jüri için soru-cevap hazırlığı:
  - "Güvenlik nasıl sağlanıyor?" → RLS + JWT + HitL cevabı
  - "Ajan nasıl çalışıyor?" → LangGraph + Gemini tool calling
  - "Ölçeklenebilir mi?" → PostgreSQL RLS + Redis cache + multi-model
  - "Para kazanma modeli?" → Freemium: ücretsiz 2 tablo, Pro'da sınırsız
  - "Rakiplerden farkı?" → Hazır + özelleştirilebilir + ajan entegrasyonu

---

## Jüri Değerlendirme Kriterleri (Tahmin)

| Kriter | Ağırlık | Finva Stratejisi |
|--------|---------|-----------------|
| Yenilikçilik | %25 | NocoBase + AI agent birleşimi |
| Teknik derinlik | %25 | LangGraph + multi-model + RLS |
| Kullanılabilirlik | %20 | Demo veriler + smooth UX |
| Pazar potansiyeli | %15 | Türkiye'de 4M+ KOBİ + 25M yatırımcı |
| Sunum kalitesi | %15 | Script + demo video |
