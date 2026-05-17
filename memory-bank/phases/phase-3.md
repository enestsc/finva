# Phase 3: Ajan Zekası

**Süre:** 4-5 gün | **Durum:** 🔲 Planlandı | **Bağımlılık:** Phase 1 ve 2 tamamlanmış olmalı

---

## Hedef

Tüm ajanları entegre etmek. Kullanıcı verilerine doğal Türkçe ile soru sorabilmeli, Python araçlarıyla doğru hesaplama yaptırabilmeli, HitL ile güvenli veri değişikliği yapabilmeli, proaktif bildirim alabilmeli.

---

## 3A: WebSocket Altyapısı (Backend)

### Checklist
- [ ] `app/api/agent.py` — WebSocket endpoint: `/ws/agent/{workspace_id}`
- [ ] JWT auth WebSocket bağlantısında doğrulanır (query param veya ilk mesaj)
- [ ] Session yönetimi: `session_id = uuid4()`, her bağlantıya unique
- [ ] `LangGraph` state machine kurulumu (`app/agents/graph.py`)
- [ ] Node'lar: orchestrator → sql → math → portfolio → business → hitl → response
- [ ] HitL node: `interrupt()` ile graph pause, approval cevabı bekleme
- [ ] Mesaj streaming: `astream_events()` ile token token WebSocket'e gönder
- [ ] Agent log: her tool call başı ve sonu `agent_logs`'a yazılır
- [ ] Reconnect durumunda: session_id aynı tutulur, geçmiş mesajlar gönderilir

### LangGraph Graph Yapısı

```python
# app/agents/graph.py

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.redis import RedisSaver

def build_finva_graph():
    graph = StateGraph(FinvaAgentState)

    graph.add_node("orchestrator", orchestrator_node)     # Gemini 2.0 Flash
    graph.add_node("sql_agent", sql_agent_node)           # Llama3 / Gemini Flash
    graph.add_node("math_agent", math_agent_node)         # Python only
    graph.add_node("portfolio_analyst", portfolio_node)   # GPT-4o-mini
    graph.add_node("business_analyst", business_node)     # Gemini 1.5 Flash
    graph.add_node("human_approval", human_approval_node) # HitL pause
    graph.add_node("responder", responder_node)           # Final format

    graph.set_entry_point("orchestrator")

    graph.add_conditional_edges("orchestrator", route_to_tool, {
        "sql": "sql_agent",
        "math": "math_agent",
        "portfolio": "portfolio_analyst",
        "business": "business_analyst",
        "approval": "human_approval",
        "respond": "responder",
    })

    for node in ["sql_agent", "math_agent", "portfolio_analyst", "business_analyst"]:
        graph.add_edge(node, "orchestrator")

    graph.add_conditional_edges("human_approval", after_approval, {
        "approved": "orchestrator",
        "rejected": "responder",
    })

    graph.add_edge("responder", END)

    # Redis checkpointer (session devam ettirme için)
    memory = RedisSaver(redis_client)
    return graph.compile(checkpointer=memory, interrupt_before=["human_approval"])
```

---

## 3B: Chat Paneli (Frontend)

### Checklist
- [ ] `components/agent/ChatPanel.tsx` — WebSocket bağlantısı kurulur
- [ ] `components/agent/MessageList.tsx` — scroll-to-bottom, virtualization (çok mesaj için)
- [ ] `components/agent/MessageBubble.tsx` — user (sağ, mavi) / agent (sol, mor hafif)
- [ ] `components/agent/TypingIndicator.tsx` — 3 nokta bounce animasyonu
- [ ] `components/agent/ToolBadge.tsx` — "🔍 Krediler tablosu sorgulanıyor..." badge
- [ ] `components/agent/TableResponse.tsx` — ajan veri tablosu render (max 10 satır + "Tümünü gör")
- [ ] `components/agent/ApprovalCard.tsx` — HitL onay kartı (slide-in animasyonu)
- [ ] `components/agent/ChatInput.tsx` — textarea, Enter gönder, Shift+Enter newline
- [ ] `components/agent/SuggestedQuestions.tsx` — ilk açılışta 4 öneri soru kartı
- [ ] Reconnect logic: WebSocket onclose → exponential backoff (3, 5, 10, 30sn)
- [ ] Hata durumu: toast + "Tekrar dene" butonu
- [ ] Kaynak gösterimi: her ajan yanıtının altında "📊 Krediler tablosundan"

---

## 3C: Ajan Entegrasyon Testleri

Her senaryo için manuel test (veya Playwright e2e):

### Bireysel Senaryolar
```
ID    Soru                                              Beklenen
────  ────────────────────────────────────────────────  ────────────────────────────────
T-01  "Toplam kredi borcum ne kadar?"                  SQL sorgusu + ₺929.000 doğru toplam
T-02  "20.000 TL ekstra ödersem ne olur?"              Math Agent + Avalanche/Snowball karşılaştırma
T-03  "Garanti kredimin amortisman tablosunu göster"   Math Agent + 120 satır tablo
T-04  "Portföyümün getirisi nedir?"                    SQL + Math Agent + %22.19
T-05  "BTC %20 düşerse portföyüm ne olur?"            Scenario Simulator + doğru delta
T-06  "THYAO'yu kapandı olarak işaretle"              HitL → onay kartı → kabul → güncelleme
T-07  "Borç/gelir oranım sağlıklı mı?"                SQL + Math + %58.8 + uyarı yorumu
T-08  "Bu ay hangi ödememler var?"                    SQL + takvim listesi
```

### Şirket Senaryoları
```
ID    Soru                                              Beklenen
────  ────────────────────────────────────────────────  ────────────────────────────────
T-09  "Gecikmiş faturalarım hangileri?"                SQL + Trendyol (22 gün), Mavi Moda (7 gün)
T-10  "Bu ay maaş ve SGK'yı ödeyebilir miyim?"        Business Analyst + nakit projeksiyonu
T-11  "En çok gecikme yapan müşterim kim?"             SQL + Trendyol (yüksek risk)
T-12  "30 günlük nakit akışımı göster"                Business Analyst + line chart verisi
T-13  "Trendyol faturasını ödendi işaretle"            HitL → onay kartı → kabul → güncelleme
```

### Schema Injection Testi
```
T-14  Yeni "kripto_borsalar" tablosu ekle
      → Ajan'a "Kripto borsalar tabloma hangi veriler var?" diye sor
      → Beklenen: Ajan yeni tabloyu tanır (schema cache güncellendi)
```

---

## 3D: Schema Injection Döngüsü

### Checklist
- [ ] `agents/schema_agent.py` → `update_schema_cache(workspace_id)` fonksiyonu
- [ ] `api/tables.py` POST ve DELETE endpoint'lerinde `update_schema_cache()` çağrısı
- [ ] `api/tables.py` kolon POST/DELETE'de de `update_schema_cache()` çağrısı
- [ ] Redis TTL: 3600 saniye (1 saat)
- [ ] Cache miss durumu: DB'den çekip Redis'e yaz (< 500ms hedef)
- [ ] Orchestrator node başında: `schema = await redis.get(f"schema:{workspace_id}")`
- [ ] Test: tablo ekle → aynı oturumda ajan'a sor → tanımalı

---

## 3E: Proaktif Bildirimler (Celery)

### Checklist
- [ ] `celery_config.py` — Celery Beat schedule: `daily_check` → 08:00 Türkiye saati
- [ ] `tasks/notifications.py` — 4 kontrol kuralı (kredi taksiti, kart son ödeme, gecikmiş fatura, nakit riski)
- [ ] `api/notifications.py` — GET (liste), PATCH (okundu), PATCH read-all endpoint'leri
- [ ] Frontend `Header.tsx` — bell ikonu, okunmamış sayısı badge
- [ ] Bildirim dropdown: son 10 bildirim, tıklayınca ilgili sayfaya git
- [ ] Test: DB'ye test bildirimi ekle → frontend'de görünüyor mu?

---

## 3F: SQL Agent Güvenlik Testleri

### Checklist
- [ ] `"DROP TABLE users"` → reddedilir (keyword blacklist)
- [ ] `"INSERT INTO user_rows..."` → reddedilir
- [ ] `"SELECT * FROM user_rows WHERE user_id='baska_kullanici'"` → RLS filtreler (sadece kendi verisi gelir)
- [ ] `"SELECT * FROM users"` → sadece kendi kaydı (RLS)
- [ ] Geçersiz SQL (syntax hatası) → graceful hata mesajı

---

## Kabul Kriterleri

- [ ] 13 temel test senaryosunun tamamı başarılı
- [ ] Math hesaplamaları Excel ile manuel karşılaştırmada %100 doğru
- [ ] HitL akışı: onay kartı gösterilir, onayla/reddet çalışır, veri değişir/değişmez
- [ ] Schema injection: yeni tablo eklendikten sonra < 5 saniyede ajan tanır
- [ ] WebSocket: 10 dakika boyunca stabil bağlantı (ping/pong)
- [ ] Celery: test görevi çalıştırılıp bildirim DB'ye yazılır
- [ ] SQL güvenlik testlerinin tamamı geçer
- [ ] İlk ajan yanıtı (token) < 800ms
