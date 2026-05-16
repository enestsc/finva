# Phase 1: Bireysel MVP

**Süre:** 4-5 gün | **Durum:** 🔲 Planlandı | **Bağımlılık:** Phase 0 tamamlanmış olmalı

---

## Hedef
Bireysel kategorisindeki kullanıcıların borç takibi, yatırım portföyü ve kişisel bütçe yönetimi yapabilmesi.

---

## 1A: Dinamik Tablo Motoru (Tüm fazlar için temel)

### Backend
- [ ] `GET /api/tables` — Workspace tablolarını listele
- [ ] `POST /api/tables` — Yeni tablo oluştur
- [ ] `DELETE /api/tables/{id}` — Tablo sil
- [ ] `POST /api/tables/{id}/columns` — Kolon ekle
- [ ] `PUT /api/tables/{id}/columns/{col_id}` — Kolon güncelle
- [ ] `GET /api/tables/{id}/rows` — Satırları listele (sayfalama + filtreleme)
- [ ] `POST /api/tables/{id}/rows` — Satır ekle
- [ ] `PUT /api/tables/{id}/rows/{row_id}` — Satır güncelle
- [ ] `DELETE /api/tables/{id}/rows/{row_id}` — Satır sil

### Frontend — Dinamik Grid Bileşeni
```
┌─────────────────────────────────────────────┐
│ 🏦 Kredilerim                    [+ Ekle]   │
├──────────┬──────────┬──────────┬────────────┤
│ Banka    │ Tür      │ Bakiye   │ Taksit     │
├──────────┼──────────┼──────────┼────────────┤
│ Garanti  │ Konut    │ ₺682K    │ ₺12.420/ay │
│ Yapı K.  │ Taşıt    │ ₺195K    │ ₺9.834/ay  │
│ Halkbank │ İhtiyaç  │ ₺52K     │ ₺4.210/ay  │
├──────────┴──────────┴──────────┴────────────┤
│ TOPLAM                          ₺929.000    │
└─────────────────────────────────────────────┘
```

- [ ] Tablo grid bileşeni (kolon tipine göre render: para, yüzde, tarih, select)
- [ ] Satır ekleme modal'ı
- [ ] Satır düzenleme (inline edit)
- [ ] Kolon sıralama ve filtreleme
- [ ] Renk kodlama (kırmızı: gecikmiş, sarı: yaklaşan, yeşil: normal)

---

## 1B: Bireysel Dashboard

### Özet Kartlar (Summary Cards)
```
┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ Toplam Borç  │ │ Aylık Taksit │ │ Portföy      │ │ Net Tasarruf │
│ ₺929.000     │ │ ₺26.465      │ │ ₺2.176.880   │ │ ₺1.184       │
│ 3 aktif kredi│ │ %58.8 gelir  │ │ +22.2% getiri│ │ ⚠️ Düşük     │
└──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘
```

### Grafikler
- [ ] Borç azalma trendi (Area chart — 6 aylık)
- [ ] Portföy dağılımı (Pie chart — varlık türüne göre)
- [ ] Gelir-gider dengesi (Bar chart — aylık)
- [ ] Kredi taksit takvimi (Timeline — önümüzdeki 3 ay)

---

## 1C: Borç & Kredi Sayfaları

### Kredi Detay Sayfası
- [ ] Seçili kredi için amortisman tablosu görüntüleme
- [ ] Anapara/faiz dağılım grafiği (stacked area)
- [ ] "Erken Ödeme Simülatörü" butonu → modal → sonuç

### Kredi Kartı Sayfası
- [ ] Kart listesi (renk kodlu: son ödeme tarihine göre)
- [ ] Son ödeme tarihi 5 günden az → kırmızı banner uyarı
- [ ] Toplam kullanım oranı progress bar

---

## 1D: Yatırım Portföyü Sayfaları

### Ana Portföy Görünümü
```
┌─────────────────────────────────────────────────────┐
│ PORTFÖY ÖZETİ                                       │
│ Toplam Değer: ₺2.176.880  | Net Kar: +₺395.380     │
│ Getiri: +22.2%             | Günlük Değişim: +0.8%  │
├─────────────────────────────────────────────────────┤
│ [Hisseler] [Kripto] [Döviz&Altın] [Tüm Varlıklar]  │
├──────────┬────────┬───────────┬────────┬────────────┤
│ Sembol   │ Adet   │ Alış      │ Güncel │ Kar/Zarar  │
├──────────┼────────┼───────────┼────────┼────────────┤
│ THYAO    │ 1.500  │ ₺235.40   │ ₺312.80│ +32.8% 🟢  │
│ ASELS    │   800  │ ₺89.50    │ ₺127.60│ +42.6% 🟢  │
│ EREGL    │ 2.000  │ ₺48.20    │ ₺44.80 │ -7.1%  🔴  │
│ BTC      │  0.25  │ ₺2.85M    │ ₺3.42M │ +20.0% 🟢  │
└──────────┴────────┴───────────┴────────┴────────────┘
```

- [ ] Sekme bazlı filtreleme (Hisseler / Kripto / Döviz / Altın)
- [ ] Kar/zarar renk kodlaması
- [ ] Varlık ekleme/düzenleme modal'ı
- [ ] Fiyat güncelleme (manuel)

---

## 1E: Kişisel Bütçe Sayfası
- [ ] Gelir-gider listesi (aylık görünüm)
- [ ] Kategori bazlı dağılım (Donut chart)
- [ ] Borç/gelir oranı göstergesi (gauge chart)
- [ ] Aylık karşılaştırma (önceki ay vs bu ay)

---

## Kabul Kriterleri
- Demo veriler üzerinde tüm grafikler doğru render edilmeli
- Tablo CRUD işlemleri çalışmalı
- Responsive: tablet ve desktop boyutlarında düzgün görünmeli
- Sayfa yüklenme: < 2 saniye
