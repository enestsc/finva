"""
Portföy Matematik Araçları
---------------------------
- calculate_portfolio_return()  → Toplam getiri, pozisyon bazlı analiz
- calculate_position_scenario() → What-if: fiyat değişimi etkisi

Saf Python + Decimal — LLM kullanılmaz.
"""

from decimal import Decimal, ROUND_HALF_UP, getcontext
from datetime import date, timedelta
from typing import Any, Dict, List

getcontext().prec = 28


def calculate_portfolio_return(
    pozisyonlar: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Portföy toplam getiri ve pozisyon bazlı analiz hesaplar.
    
    Args:
        pozisyonlar: [
            {
                "sembol": "THYAO",
                "varlik_adi": "...",
                "varlik_turu": "Hisse",
                "miktar": 1500,
                "alis_fiyati": 235.40,
                "guncel_fiyat": 312.80,
            },
            ...
        ]
    
    Returns:
        dict: toplam maliyet, değer, getiri, pozisyon detayları
    """
    if not pozisyonlar:
        return {
            "toplam_maliyet": 0,
            "toplam_deger": 0,
            "mutlak_getiri": 0,
            "getiri_yuzdesi": 0,
            "pozisyonlar": [],
            "en_iyi": None,
            "en_kotu": None,
        }
    
    toplam_maliyet = Decimal("0")
    toplam_deger = Decimal("0")
    pozisyon_detaylari = []
    
    for p in pozisyonlar:
        miktar = Decimal(str(p.get("miktar", 0) or 0))
        alis = Decimal(str(p.get("alis_fiyati", 0) or 0))
        guncel = Decimal(str(p.get("guncel_fiyat", 0) or 0))
        
        maliyet = miktar * alis
        deger = miktar * guncel
        getiri_tl = deger - maliyet
        getiri_pct = ((deger / maliyet - 1) * 100).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        ) if maliyet > 0 else Decimal("0")
        
        toplam_maliyet += maliyet
        toplam_deger += deger
        
        pozisyon_detaylari.append({
            "sembol": p.get("varlik_adi") or p.get("sembol", ""),
            "varlik_turu": p.get("varlik_turu", ""),
            "miktar": float(miktar),
            "alis_fiyati": float(alis),
            "guncel_fiyat": float(guncel),
            "maliyet": float(maliyet.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            "deger": float(deger.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            "getiri_tl": float(getiri_tl.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            "getiri_pct": float(getiri_pct),
        })
    
    # Portföy ağırlıkları
    for p in pozisyon_detaylari:
        p["portfoy_agirligi"] = round(
            (p["deger"] / float(toplam_deger) * 100) if toplam_deger > 0 else 0, 1
        )
    
    mutlak_getiri = toplam_deger - toplam_maliyet
    getiri_yuzdesi = (
        (mutlak_getiri / toplam_maliyet * 100).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        ) if toplam_maliyet > 0 else Decimal("0")
    )
    
    # En iyi ve en kötü performans
    if pozisyon_detaylari:
        sorted_by_perf = sorted(pozisyon_detaylari, key=lambda x: x["getiri_pct"])
        en_kotu = sorted_by_perf[0]
        en_iyi = sorted_by_perf[-1]
    else:
        en_iyi = en_kotu = None
    
    return {
        "toplam_maliyet": float(toplam_maliyet.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "toplam_deger": float(toplam_deger.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "mutlak_getiri": float(mutlak_getiri.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "getiri_yuzdesi": float(getiri_yuzdesi),
        "pozisyonlar": pozisyon_detaylari,
        "en_iyi": {"sembol": en_iyi["sembol"], "getiri_pct": en_iyi["getiri_pct"]} if en_iyi else None,
        "en_kotu": {"sembol": en_kotu["sembol"], "getiri_pct": en_kotu["getiri_pct"]} if en_kotu else None,
    }


def calculate_position_scenario(
    pozisyonlar: List[Dict[str, Any]],
    varlik_sembol: str,
    degisim_yuzdesi: float,
) -> Dict[str, Any]:
    """
    What-if: Belirli bir varlığın fiyatı değişseydi portföy ne olurdu?
    
    Args:
        pozisyonlar: Mevcut portföy pozisyonları
        varlik_sembol: Etkilenecek varlık adı
        degisim_yuzdesi: Fiyat değişim yüzdesi (negatif = düşüş)
    
    Returns:
        dict: eski ve yeni portföy değeri, etki analizi
    """
    # Mevcut portföy değeri
    current = calculate_portfolio_return(pozisyonlar)
    eski_toplam = Decimal(str(current["toplam_deger"]))
    
    # Etkilenen pozisyonu bul ve güncelle
    degisim = Decimal(str(degisim_yuzdesi)) / Decimal("100")
    etkilenen = None
    simule_pozisyonlar = []
    
    for p in pozisyonlar:
        sembol = p.get("varlik_adi") or p.get("sembol", "")
        if sembol == varlik_sembol:
            etkilenen = p
            guncel = Decimal(str(p.get("guncel_fiyat", 0) or 0))
            yeni_fiyat = guncel * (1 + degisim)
            p_copy = dict(p)
            p_copy["guncel_fiyat"] = float(yeni_fiyat.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            simule_pozisyonlar.append(p_copy)
        else:
            simule_pozisyonlar.append(p)
    
    if not etkilenen:
        return {"error": f"Varlık bulunamadı: {varlik_sembol}"}
    
    # Simüle edilmiş portföy değeri
    simulated = calculate_portfolio_return(simule_pozisyonlar)
    yeni_toplam = Decimal(str(simulated["toplam_deger"]))
    
    deger_farki = yeni_toplam - eski_toplam
    portfoy_etkisi_pct = (deger_farki / eski_toplam * 100).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    ) if eski_toplam > 0 else Decimal("0")
    
    # Etkilenen varlığın mevcut değeri
    miktar = Decimal(str(etkilenen.get("miktar", 0) or 0))
    guncel = Decimal(str(etkilenen.get("guncel_fiyat", 0) or 0))
    mevcut_deger = miktar * guncel
    yeni_deger = mevcut_deger * (1 + degisim)
    
    return {
        "etkilenen_varlik": varlik_sembol,
        "degisim_yuzdesi": degisim_yuzdesi,
        "mevcut_deger": float(mevcut_deger.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "yeni_deger": float(yeni_deger.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "deger_farki": float((yeni_deger - mevcut_deger).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "portfoy_etkisi_pct": float(portfoy_etkisi_pct),
        "eski_portfoy_toplami": float(eski_toplam.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "yeni_portfoy_toplami": float(yeni_toplam.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
    }


def calculate_maas(brut_maas: float) -> Dict[str, Any]:
    """
    2026 yılı Türkiye brüt maaş → net maaş hesabı.
    SGK, işsizlik, gelir vergisi dilimlerine göre.
    
    Args:
        brut_maas: Brüt maaş tutarı (₺)
    
    Returns:
        dict: SGK, vergi, net maaş, işveren maliyeti
    """
    P = Decimal(str(brut_maas))
    
    # SGK işçi payı: %14
    sgk_isci = (P * Decimal("0.14")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    
    # İşsizlik sigortası işçi payı: %1
    issizlik_isci = (P * Decimal("0.01")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    
    # Gelir vergisi matrahı
    vergi_matrahi = P - sgk_isci - issizlik_isci
    
    # Gelir vergisi dilimleri (2026 tahmini)
    vergi = Decimal("0")
    dilimler = [
        (Decimal("110000"), Decimal("0.15")),
        (Decimal("230000"), Decimal("0.20")),
        (Decimal("870000"), Decimal("0.27")),
        (Decimal("3000000"), Decimal("0.35")),
    ]
    kalan = vergi_matrahi
    onceki_sinir = Decimal("0")
    for sinir, oran in dilimler:
        if kalan <= 0:
            break
        dilim_miktari = min(kalan, sinir - onceki_sinir)
        vergi += dilim_miktari * oran
        kalan -= dilim_miktari
        onceki_sinir = sinir
    if kalan > 0:
        vergi += kalan * Decimal("0.40")
    
    vergi = vergi.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    net_maas = P - sgk_isci - issizlik_isci - vergi
    
    # İşveren maliyeti
    sgk_isveren = (P * Decimal("0.155")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    issizlik_isveren = (P * Decimal("0.02")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    toplam_isveren = P + sgk_isveren + issizlik_isveren
    
    return {
        "brut_maas": float(P),
        "sgk_isci": float(sgk_isci),
        "issizlik_isci": float(issizlik_isci),
        "gelir_vergisi": float(vergi),
        "net_maas": float(net_maas.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "sgk_isveren": float(sgk_isveren),
        "issizlik_isveren": float(issizlik_isveren),
        "toplam_isveren_maliyeti": float(toplam_isveren.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
    }


def calculate_cashflow_projection(
    bekleyen_tahsilatlar: List[Dict[str, Any]],
    planlanan_odemeler: List[Dict[str, Any]],
    baslangic_kasasi: float,
    gun_sayisi: int = 30,
) -> Dict[str, Any]:
    """Gun bazinda nakit akisi projeksiyonu uretir."""
    if gun_sayisi <= 0:
        raise ValueError("gun_sayisi sifirdan buyuk olmalidir.")

    timeline: Dict[str, Dict[str, Decimal]] = {}

    def ensure_day(day_key: str) -> Dict[str, Decimal]:
        if day_key not in timeline:
            timeline[day_key] = {"giris": Decimal("0"), "cikis": Decimal("0")}
        return timeline[day_key]

    for tahsilat in bekleyen_tahsilatlar:
        tarih = tahsilat.get("beklenen_tarih")
        if not tarih:
            continue
        day = ensure_day(str(tarih))
        day["giris"] += Decimal(str(tahsilat.get("tutar", 0) or 0))

    for odeme in planlanan_odemeler:
        tarih = odeme.get("odeme_tarihi")
        if not tarih:
            continue
        day = ensure_day(str(tarih))
        day["cikis"] += Decimal(str(odeme.get("tutar", 0) or 0))

    bakiye = Decimal(str(baslangic_kasasi or 0))
    min_bakiye: Dict[str, Any] | None = None
    max_bakiye: Dict[str, Any] | None = None
    acik_gunler: List[str] = []
    gunluk_bakiye: List[Dict[str, Any]] = []
    baslangic = date.today()

    for offset in range(gun_sayisi):
        current_date = baslangic + timedelta(days=offset)
        tarih = current_date.isoformat()
        day_data = timeline.get(tarih, {"giris": Decimal("0"), "cikis": Decimal("0")})
        giris = day_data["giris"]
        cikis = day_data["cikis"]
        bakiye = bakiye + giris - cikis

        row = {
            "tarih": tarih,
            "giris": float(giris.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            "cikis": float(cikis.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            "net": float((giris - cikis).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            "kumulatif": float(bakiye.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        }
        gunluk_bakiye.append(row)

        if bakiye < 0:
            acik_gunler.append(tarih)
        if min_bakiye is None or row["kumulatif"] < min_bakiye["kumulatif"]:
            min_bakiye = row
        if max_bakiye is None or row["kumulatif"] > max_bakiye["kumulatif"]:
            max_bakiye = row

    return {
        "gunluk_bakiye": gunluk_bakiye,
        "nakit_acigi_var_mi": len(acik_gunler) > 0,
        "acik_gunler": acik_gunler,
        "min_bakiye": min_bakiye,
        "max_bakiye": max_bakiye,
    }
