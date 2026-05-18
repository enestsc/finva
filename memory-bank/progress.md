# Finva - Ilerleme Takibi

---

## Faz Durumu

| Faz | Aciklama | Durum |
|-----|----------|-------|
| Phase 0 | Temel Altyapi | Tamamlandi |
| Phase 1 | Bireysel MVP | Tamamlandi |
| Phase 2 | Sirket MVP | Tamamlandi |
| Phase 3 | Ajan Zekasi | Devam Ediyor |
| Phase 4 | Demo, Polish, Deploy | Planlandi |

---

## Phase 3 - Ilk Dilim Tamamlandi

- Auth kontrollu websocket agent endpoint'i eklendi
- Frontend chat panel websocket'e baglandi
- Session history ve tool status event akisi eklendi
- Kuralli ilk orchestrator runtime'i eklendi
- Notification REST endpoint'leri eklendi
- Sidebar mini bildirim paneli eklendi
- Celery notification task iskeleti eklendi
- Runtime sirket workspace'inde veri yoksa `0` demek yerine durumu aciklayacak sekilde sertlestirildi
- `toplam net odemem ne kadar` sorusu personel net maas toplamiyla cevaplanir hale geldi
- Genel / desteklenmeyen sorular icin calisan Gemini fallback'i dogrulandi
- Sirket workspace'inde `toplam borc` sorusu operasyonel yukumluluk ozeti verecek sekilde gelistirildi
- Nakit acigi sonrasi gelen oneri / yorum follow-up sorulari artik onceki baglamdan anlasilip aksiyon cevabi donuyor
- Backend Dockerfile Railway icin `PORT` env degiskeni destekler hale getirildi

---

## Siradaki Phase 3 Isleri

1. LangGraph tabanli gercek orchestrator graph'i eklemek
2. SQL agent, math agent ve approval routing'ini runtime'dan ayristirmak
3. Schema cache / injection dongusunu eklemek
4. WebSocket yanitlarini daha zengin agent UI bilesenlerine ayirmak
5. Notification kurallarini gercek veriyle calistirmak
