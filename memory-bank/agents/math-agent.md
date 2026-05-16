# Ajan: Financial Math Agent (Pure Python)

---

## Kimlik & Rol

| Alan | Değer |
|------|-------|
| **Tip** | LLM YOK — Saf Python araçlar |
| **Yetki** | Hesaplama only |
| **Tetikleyen** | Orkestratör — financial_math_tool çağrısı |
| **Gecikme** | < 50ms (CPU hesaplama) |
| **Doğruluk** | %100 deterministik |

---

## Neden LLM Kullanmıyor?

LLM'ler aritmetik ve finansal hesaplamalarda hata yapabilir (hallucination). Faiz hesabı, amortisman tablosu veya portföy getirisi gibi kritik hesaplamalar kesinlikle Python ile yapılmalı.

---

## Araç Fonksiyonları

```python
# tools/amortization.py

from decimal import Decimal, ROUND_HALF_UP
from dataclasses import dataclass
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta

@dataclass
class AmortizationRow:
    taksit_no: int
    tarih: date
    taksit_tutari: Decimal
    anapara_payi: Decimal
    faiz_payi: Decimal
    kalan_bakiye: Decimal

def calculate_amortization_schedule(
    anapara: float,
    aylik_faiz_orani: float,   # % cinsinden, örn: 2.89
    vade_ay: int,
    baslangic_tarihi: date = None
) -> dict:
    """
    Tam amortisman tablosu hesaplar.
    
    Args:
        anapara: 500000  (TL)
        aylik_faiz_orani: 2.89  (%)
        vade_ay: 120  (ay)
        baslangic_tarihi: İlk taksit tarihi
    
    Returns:
        {
            "aylik_taksit": 14523.45,
            "toplam_odeme": 1742814.00,
            "toplam_faiz": 1242814.00,
            "schedule": [AmortizationRow, ...]
        }
    """
    r = Decimal(str(aylik_faiz_orani)) / Decimal('100')
    P = Decimal(str(anapara))
    n = vade_ay
    
    # Aylık taksit formülü: PMT = P * r * (1+r)^n / ((1+r)^n - 1)
    if r == 0:
        monthly_payment = P / n
    else:
        factor = (1 + r) ** n
        monthly_payment = P * r * factor / (factor - 1)
    
    monthly_payment = monthly_payment.quantize(Decimal('0.01'), ROUND_HALF_UP)
    
    schedule = []
    balance = P
    start = baslangic_tarihi or date.today()
    
    for i in range(1, n + 1):
        interest = (balance * r).quantize(Decimal('0.01'), ROUND_HALF_UP)
        principal = monthly_payment - interest
        
        if i == n:  # Son taksit düzeltme
            principal = balance
            monthly_payment = principal + interest
        
        balance -= principal
        if balance < 0:
            balance = Decimal('0')
        
        payment_date = start + relativedelta(months=i-1)
        schedule.append(AmortizationRow(i, payment_date, monthly_payment, principal, interest, balance))
    
    toplam_odeme = sum(r.taksit_tutari for r in schedule)
    
    return {
        "aylik_taksit": float(monthly_payment),
        "toplam_odeme": float(toplam_odeme),
        "toplam_faiz": float(toplam_odeme - P),
        "schedule": [vars(r) for r in schedule]
    }


def calculate_payoff_strategy(
    krediler: list[dict],
    ekstra_odeme: float,
    strateji: str = "avalanche"  # "avalanche" | "snowball"
) -> dict:
    """
    Borç ödeme stratejisi hesaplar.
    
    Avalanche: En yüksek faizli borcu önce öde → maksimum faiz tasarrufu
    Snowball: En küçük bakiyeli borcu önce öde → motivasyon artışı
    
    Returns:
        {
            "strateji": "avalanche",
            "sira": [{"banka": "Garanti", "neden": "En yüksek faiz %2.89"}],
            "toplam_faiz_tasarrufu": 47320.50,
            "kapanma_tarihi_fark_ay": 18,
            "senaryo_karsilastirma": {...}
        }
    """
    import copy
    from datetime import date
    
    # Normal ödeme (ekstra yok)
    normal_total_interest = sum(
        calculate_amortization_schedule(
            k['kalan_bakiye'], k['faiz_orani'], k['kalan_taksit']
        )['toplam_faiz'] for k in krediler
    )
    
    # Strateji ile ödeme simülasyonu
    loans = copy.deepcopy(krediler)
    
    if strateji == "avalanche":
        loans.sort(key=lambda x: x['faiz_orani'], reverse=True)
        aciklama = "En yüksek faiz oranlı kredi önce kapatılır — maksimum faiz tasarrufu"
    else:  # snowball
        loans.sort(key=lambda x: x['kalan_bakiye'])
        aciklama = "En küçük bakiyeli kredi önce kapatılır — hızlı motivasyon"
    
    # Simülasyon (basitleştirilmiş)
    strategy_interest = simulate_payoff(loans, ekstra_odeme)
    
    return {
        "strateji": strateji,
        "aciklama": aciklama,
        "oncelik_sirasi": [{"banka": l['banka'], "faiz": l['faiz_orani'], "bakiye": l['kalan_bakiye']} for l in loans],
        "normal_toplam_faiz": normal_total_interest,
        "strateji_toplam_faiz": strategy_interest,
        "faiz_tasarrufu": normal_total_interest - strategy_interest,
        "tasarruf_yuzdesi": round((normal_total_interest - strategy_interest) / normal_total_interest * 100, 1)
    }


# tools/portfolio_math.py

def calculate_portfolio_return(
    pozisyonlar: list[dict],
    baslangic_tarihi: date = None
) -> dict:
    """
    Portföy getirisi hesaplar.
    
    Args:
        pozisyonlar: [{"varlik": "THYAO", "alis_fiyati": 245.5, "guncel_fiyat": 312.0, 
                       "adet": 100, "alis_tarihi": "2025-01-15"}]
    
    Returns:
        {
            "toplam_maliyet": 1245000,
            "toplam_deger": 1567800,
            "mutlak_getiri": 322800,
            "getiri_yuzdesi": 25.93,
            "en_iyi_performans": {"varlik": "ASELS", "getiri": 45.2},
            "en_kotu_performans": {"varlik": "EREGL", "getiri": -8.3},
            "varlik_dagilimi": {...}
        }
    """
    toplam_maliyet = sum(p['alis_fiyati'] * p['adet'] for p in pozisyonlar)
    toplam_deger = sum(p['guncel_fiyat'] * p['adet'] for p in pozisyonlar)
    
    pozisyon_detaylari = []
    for p in pozisyonlar:
        maliyet = p['alis_fiyati'] * p['adet']
        deger = p['guncel_fiyat'] * p['adet']
        getiri_pct = (deger - maliyet) / maliyet * 100
        pozisyon_detaylari.append({
            **p,
            "maliyet": maliyet,
            "deger": deger,
            "getiri_tl": deger - maliyet,
            "getiri_pct": round(getiri_pct, 2),
            "portfoy_agirligi": round(deger / toplam_deger * 100, 1)
        })
    
    pozisyon_detaylari.sort(key=lambda x: x['getiri_pct'], reverse=True)
    
    return {
        "toplam_maliyet": toplam_maliyet,
        "toplam_deger": toplam_deger,
        "mutlak_getiri": toplam_deger - toplam_maliyet,
        "getiri_yuzdesi": round((toplam_deger - toplam_maliyet) / toplam_maliyet * 100, 2),
        "pozisyonlar": pozisyon_detaylari,
        "en_iyi": pozisyon_detaylari[0] if pozisyon_detaylari else None,
        "en_kotu": pozisyon_detaylari[-1] if pozisyon_detaylari else None,
    }


def calculate_scenario(
    pozisyonlar: list[dict],
    varlik_adi: str,
    degisim_yuzdesi: float
) -> dict:
    """
    What-if senaryosu: belirli bir varlık değişirse portföy ne olur?
    
    Args:
        degisim_yuzdesi: -20.0 (BTC %20 düşerse)
    
    Returns:
        {
            "etkilenen_varlik": "BTC",
            "mevcut_deger": 250000,
            "yeni_deger": 200000,
            "deger_farki": -50000,
            "portfoy_etkisi_pct": -3.2,
            "yeni_portfoy_toplami": 1517800
        }
    """
    toplam_deger = sum(p['guncel_fiyat'] * p['adet'] for p in pozisyonlar)
    
    etkilenen = next((p for p in pozisyonlar if p['varlik'] == varlik_adi), None)
    if not etkilenen:
        raise ValueError(f"{varlik_adi} portföyde bulunamadı")
    
    mevcut_deger = etkilenen['guncel_fiyat'] * etkilenen['adet']
    yeni_deger = mevcut_deger * (1 + degisim_yuzdesi / 100)
    deger_farki = yeni_deger - mevcut_deger
    
    return {
        "etkilenen_varlik": varlik_adi,
        "degisim_yuzdesi": degisim_yuzdesi,
        "mevcut_deger": mevcut_deger,
        "yeni_deger": yeni_deger,
        "deger_farki": deger_farki,
        "portfoy_etkisi_pct": round(deger_farki / toplam_deger * 100, 2),
        "eski_portfoy_toplami": toplam_deger,
        "yeni_portfoy_toplami": toplam_deger + deger_farki
    }


# tools/cashflow.py

def calculate_cashflow_projection(
    bekleyen_tahsilatlar: list[dict],
    planlanan_odemeler: list[dict],
    baslangic_kasasi: float,
    gun_sayisi: int = 30
) -> dict:
    """
    KOBİ için n günlük nakit akışı projeksiyonu.
    
    Returns:
        {
            "gunluk_bakiye": [{"tarih": "2026-06-01", "giris": 50000, "cikis": 30000, "bakiye": 120000}],
            "min_bakiye": {"tarih": "2026-06-15", "bakiye": -5000},
            "nakit_acigi_var_mi": True,
            "acik_gunler": ["2026-06-15", "2026-06-16"],
            "oneri": "15 Haziran'da nakit açığı riski. Müşteri X'in tahsilatını hızlandırın."
        }
    """
    from collections import defaultdict
    
    gunluk = defaultdict(lambda: {"giris": 0, "cikis": 0})
    
    for t in bekleyen_tahsilatlar:
        tarih = t['beklenen_tarih']
        gunluk[tarih]["giris"] += t['tutar']
    
    for o in planlanan_odemeler:
        tarih = o['odeme_tarihi']
        gunluk[tarih]["cikis"] += o['tutar']
    
    bakiye = baslangic_kasasi
    sonuclar = []
    acik_gunler = []
    
    for i in range(gun_sayisi):
        tarih = (date.today() + timedelta(days=i)).isoformat()
        giris = gunluk[tarih]["giris"]
        cikis = gunluk[tarih]["cikis"]
        bakiye = bakiye + giris - cikis
        
        sonuclar.append({
            "tarih": tarih,
            "giris": giris,
            "cikis": cikis,
            "net": giris - cikis,
            "kumulatif_bakiye": bakiye
        })
        
        if bakiye < 0:
            acik_gunler.append(tarih)
    
    return {
        "gunluk_bakiye": sonuclar,
        "nakit_acigi_var_mi": len(acik_gunler) > 0,
        "acik_gunler": acik_gunler,
        "min_bakiye": min(sonuclar, key=lambda x: x['kumulatif_bakiye']),
        "max_bakiye": max(sonuclar, key=lambda x: x['kumulatif_bakiye']),
    }
```

---

## Dispatcher (Tool Router)

```python
# agents/math_agent.py

MATH_TOOLS = {
    "amortization": calculate_amortization_schedule,
    "payoff_strategy": calculate_payoff_strategy,
    "portfolio_return": calculate_portfolio_return,
    "scenario": calculate_scenario,
    "cashflow_projection": calculate_cashflow_projection,
}

async def financial_math_tool(calculation_type: str, params: dict) -> dict:
    if calculation_type not in MATH_TOOLS:
        raise ValueError(f"Bilinmeyen hesaplama tipi: {calculation_type}")
    
    try:
        result = MATH_TOOLS[calculation_type](**params)
        return {"success": True, "result": result}
    except Exception as e:
        return {"success": False, "error": str(e)}
```
