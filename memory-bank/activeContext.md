# Finva - Aktif Baglam

---

## Guncel Durum (22 Aralik 2026)

Branch: `fix/docker-security-readme` (main'e merge edilmedi).

Yapilanlar: Docker'da frontend -> backend proxy duzeltildi (`BACKEND_URL`), `sort` parametresindeki SQL injection kapatildi,
demo tarihleri bugune gore kaydiriliyor, lint temiz, `scripts/setup-env.sh` ve `scripts/smoke_test.py` eklendi, README (EN/TR).

Acik guvenlik / kalite isleri (oncelik sirasiyla):
1. (Cozuldu) RLS devrede: uygulama `finva_app` rolu ile baglanir (migration 004, scripts/ensure_app_role.py). Production'da rol + DATABASE_URL degisikligi gerekir.
2. Production'da hiz siniri proxy IP'sine gore calisiyor.
3. Birim testi yalnizca `backend/tests/test_finance_calc.py`; CI adimlari `|| true` ile geciyor.

Eklendi: bireysel harcama takibi ve hesaplar/kartlar ekranlari (`app/api/finance.py`), oturum yenileme.
Bakiyeler elle girilir; harcama bakiyeyi/kart borcunu degistirmez.

Asagidaki notlar 19 Mayis 2026 tarihli gecmis durumdur.

---

## Su Anki Durum

| Alan | Deger |
|------|-------|
| Aktif Faz | Phase 4 |
| Durum | Phase 4 teknik kapanisa geldi; sonraki adim genel memory-bank denetimi ve son push/polish |
| Son Guncelleme | 19 Mayis 2026 |
| Aktif Branch | `feat/phase-4-demo-polish` |
| Sonraki Adim | Memory-bank eksiklerini ve faz kapanis notlarini topluca denetlemek |

---

## Bu Oturumda Tamamlananlar

### Backend
- `app/api/agent.py` ile `/ws/agent/{workspace_id}` websocket endpoint'i eklendi
- `app/agents/runtime.py` ile ilk hafif orchestrator/routing katmani eklendi
- `app/api/notifications.py` ile bildirim listeleme ve okundu endpoint'leri eklendi
- `app/tasks/notifications.py` ile Phase 3 bildirim gorev iskeleti eklendi
- `app/main.py` Phase 3 router'lariyla guncellendi
- Runtime sirket/bireysel baglamini okuyup soru routing'ini daha durust hale getirdi
- `toplam net odemem ne kadar` sorusu personel verisinden net maas toplamina baglandi
- Desteklenmeyen veya genel sorular icin calisan Gemini fallback'i eklendi
- Sirket workspace'inde `toplam borc` sorusu aylik operasyonel yukumluluk ozeti verecek sekilde iyilestirildi
- Nakit akisi acigi sonrasi gelen takip sorulari session history ile taninip somut aksiyon onerilerine baglandi
- Backend Dockerfile `PORT` env degiskeniyle Railway uyumlu hale getirildi
- LangGraph orchestrator graph'i, approval metadata akisi ve chat approval kartlari eklendi
- Notification kural motoru gunluk task olarak gercek veriyle risk bildirimi uretiyor
- Schema cache tablo / kolon mutasyonlarina baglandi
- JWT auth katmani PEM disi base64 DER anahtarlari da normalize edecek sekilde sertlestirildi; login yeniden dogrulandi
- Notification rule engine workspace bazli duplicate kontrolu ile duzeltildi; gunluk task `created` sayisi gercek insert sonucunu yansitiyor
- Memory-bank icinde 10 agent dokumaninin kod karsiligi ve Phase 3 kapsam siniri not edildi

### Frontend
- `ChatPanel` artik websocket'e baglanip tarihce, tool status ve ajan mesajlarini isliyor
- `Sidebar` icine okunmamis sayili bildirim alani eklendi
- `socket` store session_id ve reconnect mantigiyla iyilestirildi

---

## Dogrulananlar

- `python -m py_compile` temiz
- `npm exec tsc -- --noEmit` temiz
- Docker rebuild basarili
- Backend `/health` ayakta
- `register -> login -> /api/auth/me` auth akisi 200 ile dogrulandi
- Docker icinde runtime testleriyle `toplam borc`, `toplam net odeme` ve Gemini fallback dogrulandi
- Docker icinde `nakit akisimi iyilestirmek icin oneriler` ve follow-up `ne yapmaliyim` akisi dogrulandi
- Docker icinde approval olusturma, pending approval listeleme ve reject akisi dogrulandi
- Notification listeleme ve `daily_notification_check` task'i dogrulandi

---

## Bilinen Sinirlar

- LangGraph orkestrasyonu aktif olsa da tool sayisi henuz borc, portfoy, nakit akisi, fatura ve onay akislarina odakli
- Bildirim UI hala sidebar mini panel seviyesinde; daha zengin header/dropdown deneyimi sonraki fazda polish edilebilir

---

## Phase 4 Ilk Odak

- Railway/Vercel deploy smoke testleri ve environment temizligi
- Demo senaryosu icin kritik ekranlarda UX ve loading polish'i
- Chat, approval ve notification akislari icin final smoke test turu

## Phase 4 Bu Oturumda Baslananlar

- Global toast altyapisi eklendi
- Dashboard route grubu icin loading skeleton eklendi
- `app/error.tsx` ve `app/global-error.tsx` ile hata boundary ekranlari eklendi
- Sidebar bildirim paneli okunmus isaretleme ve "tumunu oku" aksiyonlariyla iyilestirildi
- Chat panel websocket error ve notification event'leri toast ile gorunur hale getirildi
- `npm exec tsc -- --noEmit` ile frontend typecheck dogrulandi
- Dashboard layout mobil/tablet icin drawer tabanli sidebar ve ajan paneliyle responsive hale getirildi
- Bireysel ve sirket modullerinde ortak bos durum kartlari eklendi
- Chat typing indicator ve approval/modal kartlari yumusak animasyonlarla polish edildi
- Favicon ve metadata branding guncellendi
- WebSocket reconnect store'u stale timer ve manuel disconnect durumlarina karsi sertlestirildi
- Phase 4 dokumanina deploy fallback plani, juri Q&A ve mermaid mimari diyagrami eklendi
