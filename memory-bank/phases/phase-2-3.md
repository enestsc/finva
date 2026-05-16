# Phase 2: Şirket MVP

**Süre:** 3-4 gün | **Durum:** 🔲 Planlandı | **Bağımlılık:** Phase 1 tamamlanmış olmalı

---

## Hedef
KOBİ/Şirket kategorisindeki kullanıcıların fatura takibi, nakit akışı yönetimi ve personel maaş takibi yapabilmesi.

---

## 2A: Şirket Dashboard

### Özet Kartlar
```
┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ Bekleyen     │ │ Gecikmiş     │ │ Bu Ay Gider  │ │ Kasa Bakiyesi│
│ Tahsilat     │ │ Tahsilat     │ │              │ │              │
│ ₺363.000     │ │ ₺216.240 🔴  │ │ ₺375.000     │ │ ₺42.000      │
│ 2 fatura     │ │ 2 fatura     │ │ Personel 72% │ │ ⚠️ Düşük     │
└──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘
```

### Grafikler
- [ ] Aylık nakit akışı (Grouped bar: tahsilat vs gider)
- [ ] Gecikme riski haritası (bubble chart: müşteri x gecikme günü x tutar)
- [ ] Gider dağılımı (pie: personel, kira, fatura, vergi)
- [ ] 30 günlük nakit akışı tahmini (line chart: kümülatif bakiye)

---

## 2B: Fatura & Tahsilat

### Fatura Listesi
```
┌────────────────────────────────────────────────────────────────┐
│ [Tüm] [Bekliyor] [Gecikmiş] [Ödendi]           [+ Yeni Fatura]│
├──────────┬──────────────────┬──────────┬──────────┬───────────┤
│ Fatura No│ Müşteri          │ Tutar    │ Vade     │ Durum     │
├──────────┼──────────────────┼──────────┼──────────┼───────────┤
│ FTR-0124 │ Özkan Giyim      │ ₺105.000 │ 31 May   │ Bekliyor  │
│ FTR-0118 │ Mavi Moda        │ ₺65.040  │ 10 May ⚠️│ 7 gün geç │
│ FTR-0109 │ Trendyol         │ ₺151.200 │ 25 Nis 🔴│ 22 gün geç│
│ FTR-0098 │ Koton            │ ₺258.000 │ 15 Haz   │ Bekliyor  │
└──────────┴──────────────────┴──────────┴──────────┴───────────┘
```

- [ ] Durum bazlı filtreleme ve renk kodlama
- [ ] Fatura oluşturma formu (tüm alanlar)
- [ ] "Ödendi işaretle" butonu → Human-in-the-Loop onayı
- [ ] Gecikme günü otomatik hesaplama + renklendirme

---

## 2C: Personel & Maaş

- [ ] Personel listesi + maaş detayları
- [ ] Brüt → Net maaş hesabı (SGK, vergi otomatik)
- [ ] Aylık toplam personel maliyeti özeti
- [ ] SGK ödeme tarihi hatırlatıcı

---

## 2D: Sabit Gider Takibi

- [ ] Gider listesi (kategori + ödeme günü + tutar)
- [ ] Aylık toplam sabit gider
- [ ] Önümüzdeki 7 günde ödenecekler listesi
- [ ] Ödeme günü yaklaşan giderler için uyarı banner

---

## Kabul Kriterleri
- Fatura CRUD tam çalışmalı
- Gecikme hesaplaması doğru olmalı
- Demo verilerle nakit akışı grafiği render edilmeli
- "Ödendi işaretle" Human-in-the-Loop akışı çalışmalı

---
---

# Phase 3: Ajan Zekası

**Süre:** 4-5 gün | **Durum:** 🔲 Planlandı | **Bağımlılık:** Phase 1 ve 2 tamamlanmış olmalı

---

## Hedef
Tüm ajanları entegre etmek. Kullanıcı, verilerine doğal dille soru sorabilmeli, hesaplama yaptırabilmeli ve onaylı veri değişikliği yapabilmeli.

---

## 3A: WebSocket Altyapısı

```python
# backend/api/agent.py
@router.websocket("/ws/agent/{workspace_id}")
async def agent_websocket(ws: WebSocket, workspace_id: str, user: User = Depends(ws_auth)):
    await ws.accept()
    session_id = str(uuid4())
    
    # Şema bağlamı yükle
    schema = await get_workspace_schema(workspace_id)
    system_prompt = await build_system_prompt(user, workspace_id, schema)
    
    try:
        while True:
            data = await ws.receive_json()
            
            if data["type"] == "message":
                # LangGraph graph'ını çalıştır
                async for event in agent_graph.astream({
                    "user_id": str(user.id),
                    "workspace_id": workspace_id,
                    "messages": data["messages"],
                    "system_prompt": system_prompt
                }):
                    await ws.send_json(event)
            
            elif data["type"] == "approval_response":
                # Human-in-the-Loop cevabı
                await handle_approval(data["approval_id"], data["approved"])
    
    except WebSocketDisconnect:
        await cleanup_session(session_id)
```

---

## 3B: Chat Paneli (Frontend)

```
┌─────────────────────────────────────┐
│ 🤖 Finva Asistanı          [−] [×]  │
├─────────────────────────────────────┤
│                                     │
│  [Kullanıcı]: Toplam kredi          │
│  borcum ne kadar?                   │
│                                     │
│  [Finva]: Aktif kredilerinizdeki    │
│  toplam kalan borcunuz:             │
│  ┌──────────────────────────────┐   │
│  │ Garanti Konut    ₺682.000    │   │
│  │ Yapı Kredi Taşıt ₺195.000    │   │
│  │ Halkbank İhtiyaç  ₺52.000    │   │
│  │ ─────────────────────────── │   │
│  │ TOPLAM           ₺929.000    │   │
│  └──────────────────────────────┘   │
│  📊 Krediler tablosundan            │
│                                     │
│  [🔴 ONAY GEREKİYOR]               │
│  Garanti kredisini ödendi           │
│  işaretlemek istiyorum.             │
│  [✅ Onayla] [❌ Reddet]            │
│                                     │
├─────────────────────────────────────┤
│ [Mesaj yazın...]           [Gönder] │
└─────────────────────────────────────┘
```

### Frontend Bileşenler
- [ ] ChatPanel bileşeni (WebSocket bağlantısı)
- [ ] Mesaj render: kullanıcı / ajan / sistem / tablo / onay
- [ ] Onay kartı (Human-in-the-Loop UI)
- [ ] Typing indicator (ajan düşünürken)
- [ ] Kaynak gösterimi ("Krediler tablosundan")
- [ ] Hata durumu (bağlantı koptu, timeout)

---

## 3C: Ajan Entegrasyon Testi

Her senaryo için test:

**Bireysel:**
- [ ] "Toplam kredi borcum ne kadar?" → SQL + doğru toplam
- [ ] "20.000 TL ekstra ödersem ne olur?" → Math agent + karşılaştırma tablosu
- [ ] "Portföyümün getirisi nedir?" → SQL + Math agent
- [ ] "BTC %20 düşerse ne olur?" → Senaryo simülatörü
- [ ] "THYAO'yu ödendi işaretle" → Human-in-the-Loop
- [ ] "Borç/gelir oranım sağlıklı mı?" → SQL + yorum

**Şirket:**
- [ ] "Gecikmiş faturalarım hangileri?" → SQL + renk kodlu liste
- [ ] "Önümüzdeki ay nakit açığına düşer miyim?" → Business Analyst + projeksiyon
- [ ] "En çok gecikme yapan müşterim kim?" → SQL + sıralama
- [ ] "Bu ay personel maliyetim ne kadar?" → SQL + Math agent

---

## 3D: Schema Injection Döngüsü

- [ ] Redis'e şema cache yazma/okuma
- [ ] Tablo ekleme/silme → cache invalidation → prompt güncelleme
- [ ] Ajan yeni tabloyu anında tanıma testi

---

## 3E: Proaktif Bildirimler

- [ ] Celery beat görevi: Sabah 08:00 günlük kontrol
- [ ] Kural 1: Kredi son ödeme tarihi 3 gün kaldı → bildirim
- [ ] Kural 2: Kredi kartı son ödeme tarihi 5 gün kaldı → bildirim
- [ ] Kural 3: Gecikmiş fatura 7 günü geçti → kritik uyarı
- [ ] Kural 4: Nakit akışı projeksiyonu negatife düşüyor → uyarı
- [ ] Frontend bildirim bell (okunmamış sayısı badge)

---

## Kabul Kriterleri
- 10 temel soru senaryosunun tamamı doğru yanıtlanmalı
- Math hesaplamaları Excel ile manuel doğrulanmalı
- Human-in-the-Loop akışı çalışmalı
- Schema injection: yeni tablo eklendikten sonra ajan tanımalı
- WebSocket bağlantısı 10 dakika süren oturumda stabil kalmalı
