# Finva - Aktif Baglam

> Bu dosya her ajan oturumunda `projectbrief.md` sonrasinda okunur.

---

## Su Anki Durum

| Alan | Deger |
|------|-------|
| Aktif Faz | Phase 2 - Sirket MVP |
| Durum | Phase 2 tamamlandi, deploy ve sonraki fazlar icin hazir |
| Son Guncelleme | 18 Mayis 2026 |
| Aktif Branch | `feat/phase-2-ve-deploy` |
| Sonraki Adim | Phase 3 veya deploy/polish icin yeni branch acmak |

---

## Tamamlanan Son Isler

### Backend
- Sirket dashboard hesaplari tamamlandi
- `POST /api/tools/cashflow-projection` genisletildi
- `GET /api/company/faturalar/gecikme-analizi` eklendi
- `POST /api/approvals` ve `POST /api/approvals/{id}/respond` ile HitL write akisi eklendi
- `GET /api/tables/by-name/{table_name}/rows` eklendi

### Frontend
- `sirket/faturalar` sayfasina detay, duzenleme, odendi isaretle ve sil onay akisleri eklendi
- `sirket/nakit-akisi` sayfasina 30/60/90 gun projeksiyon, beklenen tahsilatlar, planlanan odemeler ve ozet onerisi eklendi
- `sirket/personel` sayfasina duzenleme, kontrollu silme ve yasal odeme uyari bannerlari eklendi
- `sirket/sabit-giderler` sayfasina duzenleme, kontrollu silme ve bu hafta odenecekler paneli eklendi
- Ortak modal ve approval bilesenleri tek yerde toplandi

### Performans Notu
- Sirket sayfalari artik tablo ID'sini beklemeden `by-name` endpoint'i ile satir verisini tek istekte cekiyor
- `tables` sorgusu React Query cache'inde daha uzun tutuluyor
- Hala ilk veri cekiminde ag gecikmesi olabilir; backend uzak veritabanina baglaniyorsa bu normaldir

---

## Dogrulananlar

- `python -m py_compile` temiz
- `npm exec tsc -- --noEmit` temiz
- `docker-compose up -d --build backend frontend` basarili
- `docker-compose exec -T backend alembic upgrade head` temiz
- `GET /health` -> `{"status":"ok","environment":"development"}`
- `http://localhost:3000` HTTP 200 donuyor

---

## Teknik Notlar

- Phase 2 kapanisinda veritabani semasi degismedi, bu nedenle yeni migration yok
- `next lint` hala interaktif ESLint kurulumu bekliyor
- Onboarding demo verisi ile sirket workspace'i artik bos acilmiyor
