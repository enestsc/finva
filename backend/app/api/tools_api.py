"""
Matematik Araçları API Endpoint'leri
-------------------------------------
POST /api/tools/amortization      → Amortisman tablosu
POST /api/tools/payoff-strategy   → Avalanche / Snowball
POST /api/tools/early-payoff      → Erken ödeme simülatörü
POST /api/tools/portfolio-return  → Portföy getiri analizi
POST /api/tools/scenario          → What-if senaryo analizi
POST /api/tools/maas-hesapla      → Brüt → net maaş
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from pydantic import BaseModel, Field
from typing import Dict, List, Optional
from datetime import date
from decimal import Decimal

from app.core.database import get_db
from app.middleware.rls import get_current_user_id, set_rls_context
from app.tools.amortization import (
    calculate_amortization,
    calculate_payoff_strategy,
    calculate_early_payoff,
)
from app.tools.portfolio_math import (
    calculate_cashflow_projection,
    calculate_portfolio_return,
    calculate_position_scenario,
    calculate_maas,
)

router = APIRouter()


# ─── Pydantic Şemaları ────────────────────────────────────────────────────────

class AmortizationRequest(BaseModel):
    anapara: float = Field(gt=0, description="Kredi anapara tutarı (₺)")
    aylik_faiz_orani: float = Field(ge=0, description="Aylık faiz oranı (%)")
    vade_ay: int = Field(gt=0, le=360, description="Toplam vade (ay)")
    baslangic_tarihi: Optional[str] = None


class PayoffStrategyRequest(BaseModel):
    ekstra_odeme: float = Field(ge=0, description="Aylık ekstra ödeme (₺)")
    strateji: str = Field(default="avalanche", pattern="^(avalanche|snowball)$")


class EarlyPayoffRequest(BaseModel):
    kredi_id: Optional[str] = None  # Workspace'den otomatik çekilir
    kalan_bakiye: Optional[float] = None
    aylik_faiz_orani: Optional[float] = None
    kalan_taksit: Optional[int] = None
    erken_odeme: float = Field(gt=0, description="Yapılacak erken ödeme tutarı (₺)")


class ScenarioRequest(BaseModel):
    varlik_sembol: str = Field(description="Etkilenecek varlık adı")
    degisim_yuzdesi: float = Field(description="Fiyat değişim yüzdesi (negatif = düşüş)")


class MaasRequest(BaseModel):
    brut_maas: float = Field(gt=0, description="Brüt maaş (₺)")


class CashflowProjectionRequest(BaseModel):
    baslangic_kasasi: float = Field(description="Mevcut kasa bakiyesi (₺)")
    gun_sayisi: int = Field(default=30, ge=1, le=365, description="Projeksiyon süresi (gün)")


# ─── Yardımcı ─────────────────────────────────────────────────────────────────

async def get_workspace_id(user_id: str, db: AsyncSession) -> str:
    result = await db.execute(
        text("SELECT id FROM workspaces WHERE user_id = :uid LIMIT 1"),
        {"uid": user_id}
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Çalışma alanı bulunamadı.")
    return str(row[0])


async def get_table_rows(workspace_id: str, table_name: str, db: AsyncSession) -> List[Dict]:
    """Tablo adına göre satırları döner."""
    result = await db.execute(
        text("""
            SELECT ur.data
            FROM user_rows ur
            JOIN user_tables ut ON ur.table_id = ut.id
            WHERE ut.workspace_id = :ws_id AND ut.name = :name
            AND ur.is_deleted = FALSE
        """),
        {"ws_id": workspace_id, "name": table_name}
    )
    rows = result.fetchall()
    return [row[0] if isinstance(row[0], dict) else {} for row in rows]


def parse_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "evet", "yes"}
    if isinstance(value, (int, float)):
        return bool(value)
    return False


# ─── Endpoint'ler ─────────────────────────────────────────────────────────────

@router.post("/amortization")
async def amortization(
    req: AmortizationRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Belirtilen kredi için amortisman tablosu hesaplar."""
    await set_rls_context(user_id, db)
    return calculate_amortization(
        anapara=req.anapara,
        aylik_faiz_orani=req.aylik_faiz_orani,
        vade_ay=req.vade_ay,
        baslangic_tarihi=req.baslangic_tarihi,
    )


@router.post("/payoff-strategy")
async def payoff_strategy(
    req: PayoffStrategyRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    Avalanche veya Snowball stratejisi için öncelik sırasını ve faiz tasarrufunu hesaplar.
    Kredileri workspace'den otomatik çeker.
    """
    await set_rls_context(user_id, db)
    ws_id = await get_workspace_id(user_id, db)

    krediler_data = await get_table_rows(ws_id, "krediler", db)
    if not krediler_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kredi bulunamadı. Önce kredi ekleyin."
        )

    krediler = []
    for k in krediler_data:
        if k.get("durum") == "Aktif":
            try:
                krediler.append({
                    "banka": k.get("banka", ""),
                    "kalan_bakiye": float(k.get("kalan_bakiye", 0) or 0),
                    "aylik_faiz_orani": float(k.get("aylik_faiz_orani", 0) or 0),
                    "aylik_taksit": float(k.get("aylik_taksit", 0) or 0),
                })
            except (ValueError, TypeError):
                continue

    if not krediler:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aktif kredi bulunamadı."
        )

    return calculate_payoff_strategy(
        krediler=krediler,
        ekstra_odeme=req.ekstra_odeme,
        strateji=req.strateji,
    )


@router.post("/early-payoff")
async def early_payoff(
    req: EarlyPayoffRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Erken ödeme simülasyonu — faiz tasarrufu ve vade kısalması."""
    await set_rls_context(user_id, db)

    # Eğer kredi_id verilmişse otomatik çek, yoksa parametreler zorunlu
    if req.kredi_id:
        result = await db.execute(
            text("SELECT data FROM user_rows WHERE id = :rid AND is_deleted = FALSE"),
            {"rid": req.kredi_id}
        )
        row = result.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Kredi bulunamadı.")
        data = row[0] if isinstance(row[0], dict) else {}
        kalan_bakiye = float(data.get("kalan_bakiye", 0))
        aylik_faiz = float(data.get("aylik_faiz_orani", 0))
        kalan_taksit = int(data.get("kalan_taksit", 0))
    else:
        if not all([req.kalan_bakiye, req.aylik_faiz_orani, req.kalan_taksit]):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="kredi_id veya (kalan_bakiye, aylik_faiz_orani, kalan_taksit) parametreleri gerekli."
            )
        kalan_bakiye = req.kalan_bakiye
        aylik_faiz = req.aylik_faiz_orani
        kalan_taksit = req.kalan_taksit

    return calculate_early_payoff(
        kalan_bakiye=kalan_bakiye,
        aylik_faiz_orani=aylik_faiz,
        kalan_taksit=kalan_taksit,
        erken_odeme=req.erken_odeme,
    )


@router.post("/portfolio-return")
async def portfolio_return(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Portföy getiri analizi — workspace'deki portföy verilerini kullanır."""
    await set_rls_context(user_id, db)
    ws_id = await get_workspace_id(user_id, db)

    portfoy_data = await get_table_rows(ws_id, "portfoy", db)
    if not portfoy_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portföy verisi bulunamadı."
        )

    pozisyonlar = []
    for p in portfoy_data:
        try:
            pozisyonlar.append({
                "varlik_adi": p.get("varlik_adi", ""),
                "varlik_turu": p.get("varlik_turu", ""),
                "miktar": float(p.get("miktar", 0) or 0),
                "alis_fiyati": float(p.get("alis_fiyati", 0) or 0),
                "guncel_fiyat": float(p.get("guncel_fiyat", 0) or 0),
            })
        except (ValueError, TypeError):
            continue

    return calculate_portfolio_return(pozisyonlar)


@router.post("/scenario")
async def scenario(
    req: ScenarioRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """What-if senaryo analizi — varlık fiyatı değişirse portföy ne olur?"""
    await set_rls_context(user_id, db)
    ws_id = await get_workspace_id(user_id, db)

    portfoy_data = await get_table_rows(ws_id, "portfoy", db)
    if not portfoy_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portföy verisi bulunamadı."
        )

    pozisyonlar = []
    for p in portfoy_data:
        try:
            pozisyonlar.append({
                "varlik_adi": p.get("varlik_adi", ""),
                "varlik_turu": p.get("varlik_turu", ""),
                "miktar": float(p.get("miktar", 0) or 0),
                "alis_fiyati": float(p.get("alis_fiyati", 0) or 0),
                "guncel_fiyat": float(p.get("guncel_fiyat", 0) or 0),
            })
        except (ValueError, TypeError):
            continue

    return calculate_position_scenario(
        pozisyonlar=pozisyonlar,
        varlik_sembol=req.varlik_sembol,
        degisim_yuzdesi=req.degisim_yuzdesi,
    )


@router.post("/maas-hesapla")
async def maas_hesapla(
    req: MaasRequest,
    user_id: str = Depends(get_current_user_id),
):
    """2026 yılı Türkiye brüt maaş → net maaş hesabı."""
    return calculate_maas(req.brut_maas)


@router.post("/cashflow-projection")
async def cashflow_projection(
    req: CashflowProjectionRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Fatura, sabit gider ve personel verileriyle günlük nakit projeksiyonu üretir."""
    await set_rls_context(user_id, db)
    ws_id = await get_workspace_id(user_id, db)

    faturalar = await get_table_rows(ws_id, "faturalar", db)
    sabit_giderler = await get_table_rows(ws_id, "sabit_giderler", db)
    personel = await get_table_rows(ws_id, "personel", db)
    nakit_akisi = await get_table_rows(ws_id, "nakit_akisi", db)

    bekleyen_tahsilatlar: List[Dict[str, object]] = []
    for fatura in faturalar:
        durum = str(fatura.get("durum", "") or "")
        if durum in {"Ödendi", "İptal", "Iptal"}:
            continue
        bekleyen_tahsilatlar.append(
            {
                "tutar": float(fatura.get("tutar", 0) or 0),
                "beklenen_tarih": fatura.get("vade_tarihi"),
                "aciklama": fatura.get("musteri_adi") or fatura.get("fatura_no") or "Tahsilat",
            }
        )

    today = date.today()
    planlanan_odemeler: List[Dict[str, object]] = []

    for gider in sabit_giderler:
        if str(gider.get("durum", "Aktif") or "Aktif") != "Aktif":
            continue
        odeme_gunu = min(max(int(gider.get("odeme_gunu", 1) or 1), 1), 28)
        odeme_tarihi = date(today.year, today.month, odeme_gunu)
        if odeme_tarihi < today:
            if today.month == 12:
                odeme_tarihi = date(today.year + 1, 1, odeme_gunu)
            else:
                odeme_tarihi = date(today.year, today.month + 1, odeme_gunu)
        planlanan_odemeler.append(
            {
                "tutar": float(gider.get("aylik_tutar", 0) or 0),
                "odeme_tarihi": odeme_tarihi.isoformat(),
                "aciklama": gider.get("gider_adi") or "Sabit gider",
            }
        )

    maas_odeme_tarihi = date(today.year, today.month, 1)
    if maas_odeme_tarihi < today:
        if today.month == 12:
            maas_odeme_tarihi = date(today.year + 1, 1, 1)
        else:
            maas_odeme_tarihi = date(today.year, today.month + 1, 1)

    for calisan in personel:
        if str(calisan.get("durum", "Aktif") or "Aktif") == "Ayrıldı":
            continue
        maas = calculate_maas(float(calisan.get("brut_maas", 0) or 0))
        planlanan_odemeler.append(
            {
                "tutar": maas["net_maas"],
                "odeme_tarihi": maas_odeme_tarihi.isoformat(),
                "aciklama": f"Maaş - {calisan.get('ad_soyad') or 'Çalışan'}",
            }
        )

    gerceklesen_giris = Decimal("0")
    gerceklesen_cikis = Decimal("0")
    for kayit in nakit_akisi:
        if not parse_bool(kayit.get("gerceklesti")):
            continue
        tutar = Decimal(str(kayit.get("tutar", 0) or 0))
        if str(kayit.get("tur", "") or "") == "Giriş":
            gerceklesen_giris += tutar
        else:
            gerceklesen_cikis += tutar

    varsayilan_kasa = gerceklesen_giris - gerceklesen_cikis
    baslangic_kasasi = float(
        Decimal(str(req.baslangic_kasasi)) if req.baslangic_kasasi else varsayilan_kasa
    )

    return calculate_cashflow_projection(
        bekleyen_tahsilatlar=bekleyen_tahsilatlar,
        planlanan_odemeler=planlanan_odemeler,
        baslangic_kasasi=baslangic_kasasi,
        gun_sayisi=req.gun_sayisi,
    )
