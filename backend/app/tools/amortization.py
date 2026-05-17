"""
Amortisman ve Borç Ödeme Araçları
-----------------------------------
- calculate_amortization()   → Tam amortisman tablosu
- calculate_payoff_strategy() → Avalanche / Snowball strateji
- calculate_early_payoff()   → Erken ödeme simülasyonu

Tüm hesaplamalar saf Python + Decimal — LLM kullanılmaz.
"""

from decimal import Decimal, ROUND_HALF_UP, getcontext
from datetime import date
from dateutil.relativedelta import relativedelta
from typing import Any, Dict, List, Optional

# Yüksek hassasiyet ayarla
getcontext().prec = 28


def calculate_amortization(
    anapara: float,
    aylik_faiz_orani: float,  # % olarak (örn: 2.89)
    vade_ay: int,
    baslangic_tarihi: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Sabit taksitli amortisman tablosu hesaplar (equal installment method).
    
    Args:
        anapara: Kredi anapara tutarı (₺)
        aylik_faiz_orani: Aylık faiz oranı (% olarak, örn: 2.89)
        vade_ay: Toplam vade (ay sayısı)
        baslangic_tarihi: İlk ödeme tarihi (YYYY-MM-DD)
    
    Returns:
        dict: aylik_taksit, toplam_odeme, toplam_faiz, schedule
    """
    P = Decimal(str(anapara))
    r = Decimal(str(aylik_faiz_orani)) / Decimal("100")
    n = int(vade_ay)
    
    if r == 0:
        # Faizsiz kredi
        aylik_taksit = P / Decimal(str(n))
    else:
        # M = P * [r(1+r)^n] / [(1+r)^n - 1]
        r_plus_1_n = (1 + r) ** n
        aylik_taksit = P * (r * r_plus_1_n) / (r_plus_1_n - 1)
    
    aylik_taksit = aylik_taksit.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    
    # Başlangıç tarihi
    if baslangic_tarihi:
        try:
            base_date = date.fromisoformat(baslangic_tarihi)
        except ValueError:
            base_date = date.today()
    else:
        base_date = date.today()
    
    # Tablo oluştur
    schedule = []
    kalan_bakiye = P
    
    for i in range(1, n + 1):
        faiz_payi = (kalan_bakiye * r).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        anapara_payi = aylik_taksit - faiz_payi
        
        # Son taksit yuvarlama hatasını düzelt
        if i == n:
            anapara_payi = kalan_bakiye
            aylik_taksit_son = anapara_payi + faiz_payi
        else:
            aylik_taksit_son = aylik_taksit
        
        kalan_bakiye = max(Decimal("0"), kalan_bakiye - anapara_payi)
        odeme_tarihi = base_date + relativedelta(months=i)
        
        schedule.append({
            "taksit_no": i,
            "tarih": odeme_tarihi.isoformat(),
            "taksit_tutari": float(aylik_taksit_son),
            "anapara_payi": float(anapara_payi),
            "faiz_payi": float(faiz_payi),
            "kalan_bakiye": float(kalan_bakiye),
        })
    
    toplam_odeme = sum(row["taksit_tutari"] for row in schedule)
    toplam_faiz = toplam_odeme - float(anapara)
    
    return {
        "aylik_taksit": float(aylik_taksit),
        "toplam_odeme": round(toplam_odeme, 2),
        "toplam_faiz": round(toplam_faiz, 2),
        "schedule": schedule,
    }


def calculate_payoff_strategy(
    krediler: List[Dict[str, Any]],
    ekstra_odeme: float,
    strateji: str = "avalanche",  # "avalanche" | "snowball"
) -> Dict[str, Any]:
    """
    Avalanche (yüksek faiz önce) veya Snowball (düşük bakiye önce) strateji hesabı.
    
    Args:
        krediler: [{"banka": "...", "kalan_bakiye": 0, "aylik_faiz_orani": 0, "aylik_taksit": 0}]
        ekstra_odeme: Aylık ekstra ödeme tutarı (₺)
        strateji: "avalanche" veya "snowball"
    
    Returns:
        dict: strateji açıklaması, öncelik sırası, faiz tasarrufu
    """
    if not krediler:
        return {"error": "Kredi bulunamadı."}
    
    # Sıralama
    if strateji == "avalanche":
        sorted_krediler = sorted(krediler, key=lambda k: k["aylik_faiz_orani"], reverse=True)
        aciklama = "En yüksek faiz oranlı krediyi önce kapat — maksimum faiz tasarrufu"
    else:  # snowball
        sorted_krediler = sorted(krediler, key=lambda k: k["kalan_bakiye"])
        aciklama = "En düşük bakiyeli krediyi önce kapat — hızlı motivasyon ve momentum"
    
    # Normal ödeme ile toplam faiz
    def hesapla_faiz(kredi: Dict[str, Any]) -> float:
        P = Decimal(str(kredi["kalan_bakiye"]))
        r = Decimal(str(kredi["aylik_faiz_orani"])) / Decimal("100")
        taksit = Decimal(str(kredi["aylik_taksit"]))
        if taksit <= P * r:
            return float(P * r * Decimal("120"))  # maksimum 120 ay
        toplam_faiz = Decimal("0")
        bakiye = P
        while bakiye > Decimal("0.01"):
            faiz = bakiye * r
            ana = taksit - faiz
            if ana <= 0:
                break
            toplam_faiz += faiz
            bakiye = max(Decimal("0"), bakiye - ana)
        return float(toplam_faiz)
    
    normal_faiz = sum(hesapla_faiz(k) for k in krediler)
    
    # Strateji ile toplam faiz (ekstra ödeme öncelikli krediye gider)
    strateji_faiz = 0.0
    oncelik_sirasi = []
    
    for i, kredi in enumerate(sorted_krediler):
        ekstra = ekstra_odeme if i == 0 else 0  # Sadece öncelikli krediye ekstra
        P = Decimal(str(kredi["kalan_bakiye"]))
        r = Decimal(str(kredi["aylik_faiz_orani"])) / Decimal("100")
        taksit = Decimal(str(kredi["aylik_taksit"])) + Decimal(str(ekstra))
        
        if taksit <= P * r:
            taksit = P * r + Decimal("1")
        
        toplam_faiz = Decimal("0")
        bakiye = P
        while bakiye > Decimal("0.01"):
            faiz = bakiye * r
            ana = taksit - faiz
            if ana <= 0:
                break
            toplam_faiz += faiz
            bakiye = max(Decimal("0"), bakiye - ana)
        
        strateji_faiz += float(toplam_faiz)
        
        neden = ""
        if strateji == "avalanche" and i == 0:
            neden = f"En yüksek faiz ({kredi['aylik_faiz_orani']}%)"
        elif strateji == "snowball" and i == 0:
            neden = f"En düşük bakiye (₺{kredi['kalan_bakiye']:,.0f})"
        
        oncelik_sirasi.append({
            "banka": kredi.get("banka", f"Kredi {i+1}"),
            "faiz": kredi["aylik_faiz_orani"],
            "kalan_bakiye": kredi["kalan_bakiye"],
            "neden": neden,
        })
    
    faiz_tasarrufu = max(0, normal_faiz - strateji_faiz)
    tasarruf_yuzdesi = round((faiz_tasarrufu / normal_faiz * 100), 1) if normal_faiz > 0 else 0
    
    return {
        "strateji": strateji,
        "aciklama": aciklama,
        "oncelik_sirasi": oncelik_sirasi,
        "normal_toplam_faiz": round(normal_faiz, 2),
        "strateji_toplam_faiz": round(strateji_faiz, 2),
        "faiz_tasarrufu": round(faiz_tasarrufu, 2),
        "tasarruf_yuzdesi": tasarruf_yuzdesi,
    }


def calculate_early_payoff(
    kalan_bakiye: float,
    aylik_faiz_orani: float,
    kalan_taksit: int,
    erken_odeme: float,
) -> Dict[str, Any]:
    """
    Erken ödeme yapıldığında kalan süre ve faiz tasarrufu hesaplar.
    
    Args:
        kalan_bakiye: Mevcut kalan anapara (₺)
        aylik_faiz_orani: Aylık faiz oranı (%)
        kalan_taksit: Kalan taksit sayısı
        erken_odeme: Yapılacak erken ödeme tutarı (₺)
    
    Returns:
        dict: eski ve yeni toplam faiz, tasarruf, yeni vade
    """
    # Önce mevcut taksiti hesapla
    P = Decimal(str(kalan_bakiye))
    r = Decimal(str(aylik_faiz_orani)) / Decimal("100")
    n = int(kalan_taksit)
    
    if r == 0:
        taksit = P / Decimal(str(n))
    else:
        r_plus_1_n = (1 + r) ** n
        taksit = P * (r * r_plus_1_n) / (r_plus_1_n - 1)
    
    # Eski toplam faiz
    eski_toplam_faiz = float(taksit * n) - float(P)
    
    # Erken ödeme sonrası yeni bakiye
    yeni_bakiye = max(Decimal("0"), P - Decimal(str(erken_odeme)))
    
    if yeni_bakiye == 0:
        return {
            "erken_odeme": float(erken_odeme),
            "yeni_bakiye": 0,
            "yeni_vade_ay": 0,
            "eski_toplam_faiz": round(eski_toplam_faiz, 2),
            "yeni_toplam_faiz": 0,
            "faiz_tasarrufu": round(eski_toplam_faiz, 2),
            "tasarruf_yuzdesi": 100.0,
            "mesaj": "Kredi tamamen kapandı! 🎉",
        }
    
    # Yeni vade hesabı
    if r > 0 and taksit > yeni_bakiye * r:
        yeni_n = -((yeni_bakiye * r / taksit - 1).ln() / (1 + r).ln())
        yeni_n = int(yeni_n.quantize(Decimal("1"), rounding=ROUND_HALF_UP)) + 1
        yeni_toplam_faiz = float(taksit * yeni_n) - float(yeni_bakiye)
    else:
        yeni_n = n
        yeni_toplam_faiz = eski_toplam_faiz
    
    faiz_tasarrufu = max(0, eski_toplam_faiz - yeni_toplam_faiz)
    
    return {
        "erken_odeme": float(erken_odeme),
        "yeni_bakiye": float(yeni_bakiye),
        "yeni_vade_ay": yeni_n,
        "eski_vade_ay": n,
        "eski_toplam_faiz": round(eski_toplam_faiz, 2),
        "yeni_toplam_faiz": round(yeni_toplam_faiz, 2),
        "faiz_tasarrufu": round(faiz_tasarrufu, 2),
        "tasarruf_yuzdesi": round((faiz_tasarrufu / eski_toplam_faiz * 100), 1) if eski_toplam_faiz > 0 else 0,
        "vade_kisalmasi_ay": n - yeni_n,
    }
