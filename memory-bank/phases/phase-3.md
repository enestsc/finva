# Phase 3: Ajan Zekasi

**Durum:** Tamamlandi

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
- [x] LangGraph graph
- [x] `session_id` tabanli reconnect / history restore altyapisi hazir

### 3B: Chat Paneli
- [x] ChatPanel websocket'e baglaniyor
- [x] Suggested questions aktif
- [x] Tool status ve assistant message render ediliyor
- [x] Basit source gosterimi eklendi
- [x] Sirket baglaminda `toplam net odeme` ve genel yardim sorulari daha anlamli yanit veriyor
- [x] Nakit akisi acigi sonrasi gelen takip sorulari artik aksiyon onerisine donusuyor
- [x] Sirket baglaminda `toplam borc` sorusu operasyonel yukumluluk ozeti verebiliyor
- [x] Ayrik `components/agent/*` parcali mimari
- [x] Approval card entegrasyonu chat akisina baglandi

### 3C: Bildirimler
- [x] Notification REST endpoint'leri
- [x] Sidebar mini bildirim paneli
- [x] Celery task iskeleti
- [x] Gercek kural motoru

---

## Bu Dilimde Eklenen Dosyalar

- `backend/app/api/agent.py`
- `backend/app/api/notifications.py`
- `backend/app/agents/runtime.py`
- `backend/app/tasks/notifications.py`

---

## Faz Sonucu

1. LangGraph orchestrator graph'i backend'e eklendi
2. SQL, math, business ve approval routing websocket ajan katmanina baglandi
3. Schema cache update dongusu tablo / kolon mutasyonlarina eklendi
4. Notification kurallari gunluk gorev olarak gercek veriyle calisacak hale getirildi
5. Approval akisi chat icinde onay kartlariyla kullanilabilir hale geldi
6. Follow-up baglam okuma ve Gemini fallback birlikte calisir duruma getirildi
7. JWT auth anahtar normalize katmani DER/PEM uyumlu hale getirildi ve login akisi tekrar dogrulandi
8. Notification task duplicate kontrolu workspace kapsaminda duzeltildi

---

## 10 Agent Dosyasi - Kod Karsiligi ve Gerekce

Phase 3 sonunda memory-bank'teki 10 agent dokumani urun tasarimi olarak korunuyor. Kod tarafinda bunlarin bir kismi birebir ayri modul, bir kismi ise LangGraph icinde role veya tool route olarak toplandi. Bunun nedeni Phase 3'te hizli, test edilebilir ve daha dusuk operasyonel maliyetli bir ajan omurgasi kurmakti.

| Agent dokumani | Kod durumu | Su anki karsilik | Neden bu sekilde |
|---|---|---|---|
| `orchestrator.md` | Tam karsilik var | `backend/app/agents/graph.py` | Tum agent akisini tek state graph uzerinden yonetmek icin merkezde tutuldu |
| `sql-agent.md` | Role olarak var | `handle_total_debt`, `handle_overdue_invoices`, `get_table_rows` ve SQL route'lari | Guvenli ve dar kapsamli SQL ihtiyaclari icin ayri LLM worker yerine deterministik route tercih edildi |
| `math-agent.md` | Tam karsilik var | `app/tools/portfolio_math.py` uzerinden `financial_math_tool` | Finansal hesaplarin LLM'den bagimsiz, deterministik kalmasi gerekiyordu |
| `business-analyst.md` | Role olarak var | `handle_cashflow_advice` | Sirket nakit akisi yorumlari Phase 3 icin tek route'ta toplandi |
| `notification-agent.md` | Tam karsilik var | `backend/app/tasks/notifications.py` | Proaktif bildirimler Celery task olarak ayrildi |
| `schema-agent.md` | Tam karsilik var | `backend/app/agents/schema_cache.py` | Tablo/kolon cache'ini Redis benzeri katmanda ayri tutmak gerekiyordu |
| `portfolio-analyst.md` | Kismi karsilik var | `handle_portfolio_return` + Gemini fallback | Derin portfoy yorumu yerine Phase 3'te once cekirdek getiri ve fallback tamamlandi |
| `debt-optimizer.md` | Kismi karsilik var | `handle_total_debt` | Toplam borc ve operasyonel yuk akisi var; stratejik avalanche/snowball optimizasyonu sonraya birakildi |
| `scenario-simulator.md` | Kismi karsilik var | `calculate_cashflow_projection` ve follow-up advice | Genel what-if simulasyon yerine once nakit akisi projeksiyonu canli hale getirildi |
| `report-agent.md` | Henuz ayri modul degil | Gemini fallback + notification altyapisi | Aylik rapor ureteci Phase 4/sonrasi icin backlog'da tutuldu |

### Son Durum

- Phase 3 "tamamlandi" karari, chat tabani, LangGraph routing, approval akisi, schema cache, Gemini fallback ve notification kural motorunun calisir olmasina dayanir.
- "Tum agentlar tek tek ayri Python modul" modeli zorunlu tutulmadi; bunun yerine Phase 3'te urunsel etkiyi hizli veren roller once hayata gecirildi.
- Phase 4 ve sonraki iterasyonlarda `debt-optimizer`, `scenario-simulator`, `portfolio-analyst` ve `report-agent` daha bagimsiz worker/modul yapilarina ayrilabilir.
