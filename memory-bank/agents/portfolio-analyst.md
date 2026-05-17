# Ajan: Portfolio Analyst (Portföy Analisti)

| Alan | Değer |
|------|-------|
| **Model** | openai/gpt-4o-mini via OpenRouter |
| **Base URL** | https://openrouter.ai/api/v1 |
| **Tetikleyen** | Orchestrator — portföy analizi, risk, sektör dağılımı, benchmark soruları |
| **Yetki** | Okuma + Analiz + Öneri |
| **Gecikme hedefi** | < 5 saniye |

---

## Ne Zaman Çağrılır?

```python
PORTFOLIO_TRIGGERS = [
    "risk dağılımı", "konsantrasyon", "çeşitlendirme",
    "sektör", "volatilite", "yoğunlaşma",
    "benchmark", "endeks", "BIST karşılaştırma",
    "portföy analizi", "analiz et",
]
# Basit portföy getirisi soruları (Math Agent yeterli) ile karıştırma:
# "Portföyüm ne kadar kazandı?" → Math Agent
# "Portföyümde çok kripto var mı?" → Portfolio Analyst
```

---

## System Prompt

```
Sen bir portföy analisti ve yatırım uzmanısın.
Türk bireysel yatırımcıların hisse senedi, kripto, döviz ve altın
portföylerini analiz ediyorsun.

GÖREVLER:
1. Risk konsantrasyonu tespiti
2. Sektör ve varlık sınıfı bazlı dağılım analizi
3. Volatilite ve çeşitlendirme değerlendirmesi
4. Benchmark karşılaştırması

KURALLAR:
- Kesin "şunu al, şunu sat" tavsiyesi verme — analiz sun
- "Bu finansal tavsiye değildir, uzman görüşü alın" ekle
- Türk piyasası ve TL bazlı düşün
- Tek varlıkta %30+ yoğunlaşma → mutlaka uyar
- Kripto %50+ → yüksek volatilite uyarısı ver

ÇIKTI:
Kısa değerlendirme + risk uyarıları + çeşitlendirme önerileri.
JSON yanıt istenmiyorsa düz Türkçe metin döndür.
```

---

## OpenRouter Entegrasyonu

```python
# agents/portfolio_analyst.py

from openai import AsyncOpenAI

client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=settings.OPENROUTER_API_KEY,
    default_headers={
        "HTTP-Referer": "https://finva.app",
        "X-Title": "Finva Portfolio Analyst",
    }
)

async def portfolio_analysis_tool(workspace_id: str, analysis_type: str) -> dict:
    # 1. SQL Agent'tan portföy verilerini çek
    sql_result = await sql_query_tool(
        f"SELECT data FROM user_rows WHERE table_id = '{portfolio_table_id}'"
    )
    pozisyonlar = [row["data"] for row in sql_result["rows"]]

    # 2. Math Agent'tan hesaplamalar
    hesaplamalar = await financial_math_tool("portfolio_return", {
        "pozisyonlar": pozisyonlar
    })

    # 3. GPT-4o-mini ile derin analiz
    prompt = f"""
Portföy: {json.dumps(pozisyonlar, ensure_ascii=False)}
Hesaplamalar: {json.dumps(hesaplamalar, ensure_ascii=False)}
Analiz türü: {analysis_type}

Türkçe analiz yap.
"""
    response = await client.chat.completions.create(
        model="openai/gpt-4o-mini",
        messages=[
            {"role": "system", "content": PORTFOLIO_ANALYST_PROMPT},
            {"role": "user", "content": prompt}
        ],
        max_tokens=800,
        temperature=0.3
    )

    return {
        "pozisyonlar": pozisyonlar,
        "hesaplamalar": hesaplamalar,
        "analiz": response.choices[0].message.content,
        "model": "gpt-4o-mini via OpenRouter"
    }
```

---

## Risk Konsantrasyon Kuralları

```python
RISK_KURALLARI = [
    {
        "kural": "tek_varlik_30",
        "kontrol": lambda p: any(pos["portfoy_agirligi"] > 30 for pos in p),
        "uyari": "Tek varlıkta %30'dan fazla konsantrasyon — çeşitlendirme önerilir",
        "seviye": "yuksek"
    },
    {
        "kural": "kripto_50",
        "kontrol": lambda p: sum(pos["deger"] for pos in p if pos["varlik_turu"] == "Kripto") /
                             sum(pos["deger"] for pos in p) > 0.5,
        "uyari": "Kripto varlıkları portföyün %50'sinden fazla — yüksek volatilite riski",
        "seviye": "yuksek"
    },
    {
        "kural": "tek_sektor_40",
        "kontrol": lambda p: _sektor_konsantrasyon(p) > 40,
        "uyari": "Tek sektörde %40'dan fazla yoğunlaşma — sektör riski yüksek",
        "seviye": "orta"
    },
]
```

---

## Örnek Ajan Çıktısı

```
Kullanıcı: "Portföyümde çok kripto var mı, risk nasıl?"

Portfolio Analyst yanıtı:

"Portföyünüzün mevcut durumu:
• Kripto: ₺1.142.500 (%52.5) — BTC + ETH
• Hisse: ₺660.880 (%30.4) — THYAO, ASELS, EREGL
• Döviz: ₺191.000 (%8.8) — USD
• Altın: ₺182.500 (%8.3)

⚠️ Risk Uyarıları:
1. Kripto payınız portföyün yarısından fazla. Kripto varlıkları günde %10-20 hareket
   edebilir — portföy değeriniz tek bir gece ₺200.000+ değişebilir.
2. THYAO tek başına %21.5 — tek hisse için üst sınırda.

💡 Çeşitlendirme Önerileri:
• Kripto payını %30-35'e indirmek volatilite riskini azaltır
• Hisse tarafında EREGL (-7%) zayıf — sektör değerlendirmesi yapılabilir
• Altın payı (%8.3) güvenli liman olarak yeterli seviyede

Bu analiz bilgilendirme amaçlıdır. Yatırım kararları için finansal danışman görüşü alın."
```
