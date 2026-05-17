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
from typing import Any, Dict, List, Optional

from app.core.database import get_db
from app.middleware.rls import get_current_user_id, set_rls_context
from app.tools.amortization import (
    calculate_amortization,
    calculate_payoff_strategy,
    calculate_early_payoff,
)
from app.tools.portfolio_math import (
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
