# Phase 3: Ajan Zekasi

**Durum:** Devam Ediyor

---

## Hedef

Kullaniciya dogal Turkce soru-cevap, tool routing, websocket uzerinden gercek zamanli ajan deneyimi ve guvenli write onaylari sunmak.

---

## Tamamlanan Ilk Dilim

### 3A: WebSocket Altyapisi
- [x] `/ws/agent/{workspace_id}` endpoint'i eklendi
- [x] Cookie veya token bazli auth kontrolu eklendi
- [x] `session_id` uretimi ve history replay altyapisi eklendi
- [x] Basit tool status event akisi eklendi
- [x] Gemini fallback calisir hale getirildi
- [ ] LangGraph graph
- [ ] Reconnect sonrasi tam message restore testi

### 3B: Chat Paneli
- [x] ChatPanel websocket'e baglaniyor
- [x] Suggested questions aktif
- [x] Tool status ve assistant message render ediliyor
- [x] Basit source gosterimi eklendi
- [x] Sirket baglaminda `toplam net odeme` ve genel yardim sorulari daha anlamli yanit veriyor
- [x] Nakit akisi acigi sonrasi gelen takip sorulari artik aksiyon onerisine donusuyor
- [x] Sirket baglaminda `toplam borc` sorusu operasyonel yukumluluk ozeti verebiliyor
- [ ] Ayrik `components/agent/*` parcali mimari
- [ ] Approval card entegrasyonu chat akisina baglamak

### 3C: Bildirimler
- [x] Notification REST endpoint'leri
- [x] Sidebar mini bildirim paneli
- [x] Celery task iskeleti
- [ ] Gercek kural motoru

---

## Bu Dilimde Eklenen Dosyalar

- `backend/app/api/agent.py`
- `backend/app/api/notifications.py`
- `backend/app/agents/runtime.py`
- `backend/app/tasks/notifications.py`

---

## Sonraki Adimlar

1. LangGraph orchestrator graph'i
2. SQL/math/business agent node ayrimi
3. Schema cache injection dongusu
4. Notification kurallarinin gercek veriyle calismasi
5. Approval akisini websocket ajan katmanina baglama
6. Tam stateful follow-up planning ve uzun baglam hafizasini ekleme
