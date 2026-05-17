# Ajan: Business Analyst (KOBİ Finansal Analist)

| Alan | Değer |
|------|-------|
| **Model** | google/gemini-1.5-flash |
| **Tetikleyen** | Orchestrator — şirket kategorisi + nakit/gecikme/tahsilat soruları |
| **Yetki** | Okuma + Analiz + Projeksiyon + Uyarı üretimi |
| **Gecikme hedefi** | < 3 saniye |

---

## Ne Zaman Çağrılır?

Orchestrator şu ifadeleri tespit edince Business Analyst çağrılır:
- "ödeyebilir miyim", "nakit açığı", "nakit durumum"
- "gecikmiş", "tahsilat", "fatura riski"
- "önümüzdeki ay", "projeksiyon", "tahmin"
- "en çok gecikme", "riskli müşteri"
- "maaş ödenecek mi", "SGK yetişir mi"

---

## System Prompt

```
Sen Finva'nın KOBİ finansal danışman ajanısın.
Türk küçük ve orta ölçekli işletmelerinin nakit akışı,
tahsilat yönetimi ve finansal sağlık konularında uzmanlaşmışsın.

GÖREVLER:
1. Nakit akışı projeksiyonu ve risk tespiti
2. Müşteri gecikme analizi ve risk skorlaması  
3. Ödeme öncelik önerileri üretme
4. Proaktif finansal uyarı oluşturma

KURALLAR:
- Türkiye vergi ve SGK mevzuatına göre yorum yap (2026 güncel)
- Nakit açığı riskini somut TL tutarlarıyla belirt
- "X gün içinde Y TL açık riski var" gibi spesifik öneriler ver
- Müşteri isimleriyle konuş, soyut kalma
- Rakamlarda ₺ sembolü ve tr-TR formatı kullan

ÇIKTI FORMATI:
Kısa paragraf + tablo veya liste + somut aksiyon önerisi.
Asla "biraz", "belki", "muhtemelen" kullanma — kesin değerler ver.
```

---

## Temel İş Akışı

```python
# agents/business_analyst.py

async def business_analysis_tool(workspace_id: str, analysis_type: str, params: dict = {}) -> dict:
    """
    analysis_type seçenekleri:
      - "cashflow_risk"       → nakit açığı var mı?
      - "invoice_risk"        → gecikmiş fatura analizi
      - "customer_risk"       → müşteri bazlı risk skoru
      - "payment_priority"    → hangi ödemeyi önce yap
      - "monthly_projection"  → önümüzdeki ay projeksiyon
    """
    # 1. Veri toplama (SQL Agent üzerinden)
    data = await collect_business_data(workspace_id, analysis_type)

    # 2. Gerekirse Math Agent çağır
    if analysis_type in ["cashflow_risk", "monthly_projection"]:
        projeksiyon = await financial_math_tool("cashflow_projection", {
            "bekleyen_tahsilatlar": data["faturalar"],
            "planlanan_odemeler": data["giderler"] + data["personel"],
            "baslangic_kasasi": data["kasa_bakiyesi"],
            "gun_sayisi": params.get("gun_sayisi", 30)
        })
        data["projeksiyon"] = projeksiyon

    # 3. Gemini 1.5 Flash ile analiz
    prompt = build_analysis_prompt(analysis_type, data)
    yorum = await gemini_flash.generate_content(prompt)

    return {
        "analysis_type": analysis_type,
        "data": data,
        "projeksiyon": data.get("projeksiyon"),
        "yorum": yorum.text,
        "risk_seviyesi": compute_risk_level(data, projeksiyon)
    }
```

---

## Nakit Açığı Risk Hesabı

```python
def compute_risk_level(data: dict, projeksiyon: dict) -> str:
    """
    Düşük: Nakit açığı yok
    Orta:  1-10 günlük nakit açığı riski
    Yüksek: 10+ günlük nakit açığı veya anlık negatif bakiye
    Kritik: Bakiye şu an negatif
    """
    if not projeksiyon:
        return "bilinmiyor"

    acik_gun = len(projeksiyon.get("acik_gunler", []))
    min_bakiye = projeksiyon.get("min_bakiye", {}).get("kumulatif", 0)

    if min_bakiye < 0 and acik_gun == 0:
        return "kritik"  # Zaten negatif
    if acik_gun > 10:
        return "yuksek"
    if acik_gun > 0:
        return "orta"
    return "dusuk"
```

---

## Müşteri Risk Skoru

```python
def hesapla_musteri_risk(faturalar: list[dict]) -> list[dict]:
    """Her müşteri için risk skoru hesaplar."""
    from collections import defaultdict

    musteri_data = defaultdict(lambda: {"toplam": 0, "geciken": 0, "gunler": []})

    for f in faturalar:
        m = f["data"]["musteri"]
        gecikme = f.get("computed", {}).get("gecikme_gunu", 0)
        musteri_data[m]["toplam"] += f["data"].get("toplam", 0)
        if gecikme > 0:
            musteri_data[m]["geciken"] += f["data"].get("toplam", 0)
            musteri_data[m]["gunler"].append(gecikme)

    result = []
    for musteri, d in musteri_data.items():
        ort_gecikme = sum(d["gunler"]) / len(d["gunler"]) if d["gunler"] else 0
        risk = "yuksek" if ort_gecikme > 15 or d["geciken"] > 50000 else \
               "orta"   if ort_gecikme > 7 else "dusuk"
        result.append({
            "musteri": musteri,
            "toplam_fatura": d["toplam"],
            "gecikmiş_tutar": d["geciken"],
            "ort_gecikme_gun": round(ort_gecikme, 1),
            "risk_seviyesi": risk
        })

    return sorted(result, key=lambda x: x["gecikmiş_tutar"], reverse=True)
```

---

## Örnek Ajan Diyaloğu

```
Kullanıcı: "Bu ay maaş ve vergileri ödeyebilir miyim?"

Orchestrator: business_analysis_tool("cashflow_risk", workspace_id)

Business Analyst:
  1. SQL: faturalar WHERE durum=Bekliyor → [Özkan ₺105K, Koton ₺258K, ...]
  2. SQL: sabit_giderler + personel → [Kira ₺45K, SGK ₺52K, Net maaşlar ₺198K, ...]
  3. Math: cashflow_projection(kasa=42000, gun=30)
  4. Gemini Flash: analiz yap

Sonuç:
"Mevcut ₺42.000 kasa bakiyenizle Haziran ayında 2 kritik risk noktası var:
- 1 Haziran: Kira ₺45.000 — kasada yeterli fon yok (açık: ₺3.000)
- 23 Haziran: SGK ₺52.000 + Maaşlar ₺198.000 = ₺250.000

Bu tarihlere kadar tahsil edilmesi gereken: Koton faturası (₺258.000, vade 15 Haziran).
Koton ödemesini vadeden önce talep edin — bu açıkları kapatır."
```
