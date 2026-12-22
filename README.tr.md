# Finva

[English](README.md) · **Türkçe**

Finva, bireyler ve küçük şirketler için ajan destekli bir finans çalışma alanıdır. Verileriniz
düzenlenebilir tablolarda durur (borç, yatırım, bütçe, fatura, nakit akışı, personel, sabit gider);
panolar bunları özetler, sohbet ajanı da sorularınızı yanıtlar.

> **Durum:** demo / MVP. Arayüz ve ajan şimdilik yalnızca **Türkçe**, tutarlar TL.
> Gerçek veri girmeden önce [Bilinen sınırlar](#bilinen-sınırlar) bölümünü okuyun.

## Ekran görüntüleri

![Landing page](docs/screenshots/landing.png)

| Harcama takibi | Hesaplar ve kartlar |
|---|---|
| ![Harcama takibi](docs/screenshots/harcama-takibi.png) | ![Hesaplar ve kartlar](docs/screenshots/hesaplar.png) |

| Bireysel pano | Şirket panosu |
|---|---|
| ![Bireysel pano](docs/screenshots/bireysel.png) | ![Şirket panosu](docs/screenshots/sirket.png) |
| **Borçlar** | **Nakit akışı projeksiyonu** |
| ![Borç takibi](docs/screenshots/bireysel-borclar.png) | ![Nakit akışı](docs/screenshots/sirket-nakit-akisi.png) |
| **Portföy** | **Faturalar** |
| ![Portföy](docs/screenshots/bireysel-yatirim.png) | ![Faturalar](docs/screenshots/sirket-faturalar.png) |

Görüntülerdeki veriler hazır demo verisidir.

## Özellikler

- **Harcama takibi:** aylık bütçe, harcanan / kalan, geçen aya göre değişim, kategoriler ve iki aydır
  kullanılmayan abonelik uyarısı
- **Hesaplar ve kartlar:** banka bazında bakiye, net varlık, kart hesap kesim ve son ödeme tarihleri,
  45 günlük yaklaşan kart, kredi ve abonelik ödemeleri
- İstenirse harcama/gelir banka bakiyesine veya kart borcuna işlenir; hesaptan kart borcu ödemesi
- Kira, maaş, abonelik gibi aylık kayıtlar için tek tıkla ekleme önerisi
- Gelir ve giderleri CSV olarak indirme (Türkçe Excel uyumlu)
- Kart son ödemesine 5 gün, kredi taksitine 3 gün kala uygulama içi hatırlatma
- Herkese açık tanıtım sayfası; şifre değiştirme, tüm veriyi indirme ve hesabı silme
- Portföy fiyatları elle girilir, tek pencerede güncellenir; 7 günden eskiyse uyarı çıkar
- Seçilebilir modüllerle bireysel ve şirket çalışma alanı
- Kullanıcı tanımlı tablolar ve kolonlar
- Kredi ödeme planı, borç kapatma stratejisi, portföy getirisi, maaş ve nakit akışı hesapları
- WebSocket üzerinden sohbet ajanı (LangGraph). Sık sorular Python araçlarıyla hesaplanır;
  açık uçlu sorular API anahtarı varsa Gemini'ye gider.
  Banka bakiyesi, bu ayın harcaması, abonelikler ve yaklaşan ödemeler anahtarsız yanıtlanır
- Ajanın önerdiği değişiklikler için onay adımı ve günlük risk bildirimleri

## Teknolojiler

Next.js 14 · FastAPI · PostgreSQL 16 · Redis 7 · Celery · LangGraph · Docker Compose

## Hızlı başlangıç

Gerekenler: Docker (Compose ile), `openssl`, `python3`.

```bash
git clone https://github.com/enestsc/finva.git
cd finva
./scripts/setup-env.sh
docker compose up -d --build
```

<http://localhost:3000> adresini açın, kayıt olun, çalışma alanı türünü seçin ve demo veri
seçeneğini işaretleyin.

| Servis | Adres |
|---|---|
| Web uygulaması | <http://localhost:3000> |
| API dokümanı | <http://localhost:8000/docs> |
| Adminer (veritabanı) | <http://localhost:8001> |

Port doluysa `.env` içindeki `DB_PORT`, `REDIS_PORT` veya `ADMINER_PORT` değerini değiştirin.

### Yapay zekâ anahtarı (isteğe bağlı)

`.env` içine `GEMINI_API_KEY` yazın ve `docker compose up -d` komutunu yeniden çalıştırın.

## Verileriniz

Tüm veriler bilgisayarınızdaki `postgres_data` Docker biriminde durur. `docker compose down` veriyi korur;
**`docker compose down -v` siler**.

```bash
# yedek al
docker compose exec -T db pg_dump -U finva --clean --if-exists finva_db > backup.sql
# geri yükle
docker compose exec -T db psql -U finva -d finva_db < backup.sql
```

## Güvenlik ve yayına alma

Uygulama veritabanına kısıtlı `finva_app` rolüyle bağlanır; böylece sorguda `user_id` filtresi
unutulsa bile PostgreSQL Row-Level Security kullanıcıları ayırır. Compose içinde `migrate` servisi
her `up` komutunda migration'ları çalıştırır ve rolü hazırlar. Başka bir ortamda migration'ları yeni
backend sürümünden **önce** çalıştırın (005 migration'ı olmadan hiçbir giriş çalışmaz):

1. `DATABASE_DIRECT_URL` (yetkili rol) ile `alembic upgrade head`
2. `APP_DB_PASSWORD=<güçlü parola> python scripts/ensure_app_role.py`
3. `DATABASE_URL` değerini `finva_app` rolüne çevirin
4. Uygulama bir vekil sunucunun arkasındaysa `TRUSTED_PROXY_HOPS` değerini ayarlayın

Compose portları yalnızca `127.0.0.1` üzerinde açılır ve geliştirme parolaları kullanır.

### Ücretsiz barındırma (Vercel + Render + Supabase)

1. **Supabase:** Data API kapalı bir proje açın; *Session pooler* bağlantı adresini kopyalayın.
2. **Render:** New > Blueprint > bu depo (`render.yaml`). O adresi (içinde veritabanı parolasıyla)
   `DATABASE_DIRECT_URL`, bir RS256 özel anahtarını da `JWT_SECRET_KEY` olarak yapıştırın.
   Migration'lar ve kısıtlı rol açılışta hazırlanır. Serbest sorular için sonradan `GEMINI_API_KEY` ekleyin.
3. **Vercel:** `BACKEND_URL=https://<servis>.onrender.com` ve
   `NEXT_PUBLIC_WS_URL=wss://<servis>.onrender.com` ayarlayıp yeniden yayınlayın.

Ücretsiz servis 15 dakika boş kalınca uyur (ilk istek yaklaşık bir dakika sürer); Supabase az kullanılan
ücretsiz projeleri bir hafta sonra duraklatır.

## Testler

Servisler çalışırken:

```bash
python3 scripts/smoke_test.py http://localhost:3000
docker compose exec backend pytest -q tests
docker compose exec backend python scripts/test_rls.py   # smoke testinden sonra
```

Deneme kullanıcıları oluşturur; yalnızca yerel veritabanında kullanın. İki çalıştırma arasında
bir dakika bekleyin (kimlik doğrulama uçlarında istek sınırı var).

## Bilinen sınırlar

- Her şey elle girilir: banka bağlantısı yoktur; aylık kayıtlar önerilir ama onaysız eklenmez.
- Bireysel tutarlar yalnızca TL'dir; yatırım fiyatları otomatik çekilmez.
- Arayüz yalnızca Türkçe.
- Şifre sıfırlama yok: e-posta sağlayıcısı gerekiyor.
- Maaş rakamları kaba tahmindir (koda gömülü vergi varsayımları); bordro hesabı değildir.
- Gizlilik sayfası taslaktır; yayından önce şirket bilgilerinizi ekleyip hukuki inceleme yaptırın.

## Proje yapısı

```
backend/      FastAPI uygulaması, ajanlar, Alembic migration'ları
frontend/     Next.js uygulaması
scripts/      ortam kurulumu ve duman testi
memory-bank/  tasarım notları
```
