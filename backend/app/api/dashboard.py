"""
Dashboard API endpoint'leri.

GET /api/dashboard/bireysel -> Bireysel kullanici ozet metrikleri
GET /api/dashboard/sirket   -> Sirket ozet metrikleri
"""

from datetime import date, timedelta
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.middleware.rls import get_current_user_id, set_rls_context

router = APIRouter()


async def get_workspace(user_id: str, db: AsyncSession) -> Dict[str, Any]:
    """Kullanicinin workspace bilgilerini doner."""
    result = await db.execute(
        text("SELECT id, category, active_modules FROM workspaces WHERE user_id = :uid LIMIT 1"),
        {"uid": user_id},
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calisma alani bulunamadi.",
        )
    return {"id": str(row[0]), "category": row[1], "active_modules": row[2] or []}


async def get_table_id(workspace_id: str, table_name: str, db: AsyncSession) -> Optional[str]:
    """Tablo adindan ID doner, yoksa None."""
    result = await db.execute(
        text("SELECT id FROM user_tables WHERE workspace_id = :ws_id AND name = :name LIMIT 1"),
        {"ws_id": workspace_id, "name": table_name},
    )
    row = result.fetchone()
    return str(row[0]) if row else None


async def sum_column(table_id: str, col: str, db: AsyncSession, where_filter: str = "") -> float:
    """JSONB kolondaki sayisal degerlerin toplamini doner."""
    sql = f"""
        SELECT COALESCE(SUM((data->>'{col}')::numeric), 0)
        FROM user_rows
        WHERE table_id = :tid AND is_deleted = FALSE
        {where_filter}
    """
    result = await db.execute(text(sql), {"tid": table_id})
    return float(result.scalar() or 0)


async def count_rows(table_id: str, db: AsyncSession, where_filter: str = "") -> int:
    """Tablodaki satir sayisini doner."""
    sql = f"""
        SELECT COUNT(*)
        FROM user_rows
        WHERE table_id = :tid AND is_deleted = FALSE
        {where_filter}
    """
    result = await db.execute(text(sql), {"tid": table_id})
    return int(result.scalar() or 0)


def parse_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "evet", "yes"}
    if isinstance(value, (int, float)):
        return bool(value)
    return False


@router.get("/bireysel")
async def bireysel_dashboard(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Bireysel kullanici icin tek istekte tum widget verilerini doner."""
    await set_rls_context(user_id, db)
    workspace = await get_workspace(user_id, db)
    ws_id = workspace["id"]

    response: Dict[str, Any] = {
        "toplam_borc": 0,
        "aktif_kredi_sayisi": 0,
        "aylik_taksit_toplami": 0,
        "borc_gelir_orani": 0,
        "portfoy_toplam_deger": 0,
        "portfoy_getiri_pct": 0,
        "net_tasarruf": 0,
        "tasarruf_orani": 0,
        "yaklasan_odemeler": [],
        "borclanma_trendi": [],
        "portfoy_dagilimi": [],
    }

    krediler_id = await get_table_id(ws_id, "krediler", db)
    if krediler_id:
        response["toplam_borc"] = await sum_column(
            krediler_id,
            "kalan_bakiye",
            db,
            "AND data->>'durum' = 'Aktif'",
        )
        response["aktif_kredi_sayisi"] = await count_rows(
            krediler_id,
            db,
            "AND data->>'durum' = 'Aktif'",
        )
        response["aylik_taksit_toplami"] = await sum_column(
            krediler_id,
            "aylik_taksit",
            db,
            "AND data->>'durum' = 'Aktif'",
        )
        response["borclanma_trendi"] = [
            {
                "ay": str(date.today().replace(day=1) - timedelta(days=30 * i)),
                "toplam_borc": response["toplam_borc"] * (1 + i * 0.03),
            }
            for i in range(5, -1, -1)
        ]

    kartlar_id = await get_table_id(ws_id, "kredi_kartlari", db)
    if kartlar_id:
        kart_borc = await sum_column(kartlar_id, "guncel_borc", db)
        response["toplam_borc"] += kart_borc
        response["aylik_taksit_toplami"] += await sum_column(kartlar_id, "asgari_odeme", db)

        kart_rows = await db.execute(
            text(
                """
                SELECT data->>'kart_adi', data->>'son_odeme_tarihi', data->>'asgari_odeme'
                FROM user_rows
                WHERE table_id = :tid AND is_deleted = FALSE
                AND (data->>'son_odeme_tarihi')::date <= CURRENT_DATE + INTERVAL '30 days'
                ORDER BY (data->>'son_odeme_tarihi')::date ASC
                LIMIT 5
                """
            ),
            {"tid": kartlar_id},
        )
        for row in kart_rows.fetchall():
            try:
                son_odeme = date.fromisoformat(row[1]) if row[1] else None
                kalan_gun = (son_odeme - date.today()).days if son_odeme else None
                response["yaklasan_odemeler"].append(
                    {
                        "tip": "kredi_karti",
                        "ad": row[0] or "Kart",
                        "tutar": float(row[2] or 0),
                        "son_odeme": row[1],
                        "kalan_gun": kalan_gun,
                    }
                )
            except Exception:
                pass

    portfoy_id = await get_table_id(ws_id, "portfoy", db)
    if portfoy_id:
        toplam_maliyet = await sum_column(portfoy_id, "toplam_maliyet", db)
        toplam_deger = await sum_column(portfoy_id, "guncel_deger", db)
        response["portfoy_toplam_deger"] = toplam_deger
        if toplam_maliyet > 0:
            response["portfoy_getiri_pct"] = round(
                ((toplam_deger - toplam_maliyet) / toplam_maliyet) * 100,
                2,
            )

        dagilim_result = await db.execute(
            text(
                """
                SELECT data->>'varlik_turu',
                       COALESCE(SUM((data->>'guncel_deger')::numeric), 0) AS toplam
                FROM user_rows
                WHERE table_id = :tid AND is_deleted = FALSE
                GROUP BY data->>'varlik_turu'
                """
            ),
            {"tid": portfoy_id},
        )
        toplam_portfoy = toplam_deger or 1
        for row in dagilim_result.fetchall():
            oran = round((float(row[1]) / toplam_portfoy) * 100, 1)
            response["portfoy_dagilimi"].append(
                {
                    "varlik_turu": row[0] or "Diger",
                    "toplam_deger": float(row[1]),
                    "oran": oran,
                }
            )

    gelir_gider_id = await get_table_id(ws_id, "gelir_gider", db)
    if gelir_gider_id:
        aylik_gelir = await sum_column(
            gelir_gider_id,
            "tutar",
            db,
            "AND data->>'tur' = 'Gelir'",
        )
        aylik_gider = await sum_column(
            gelir_gider_id,
            "tutar",
            db,
            "AND data->>'tur' = 'Gider'",
        )
        net_tasarruf = aylik_gelir - aylik_gider - response["aylik_taksit_toplami"]
        response["net_tasarruf"] = round(net_tasarruf, 2)
        if aylik_gelir > 0:
            response["tasarruf_orani"] = round((net_tasarruf / aylik_gelir) * 100, 1)
            response["borc_gelir_orani"] = round(
                (response["aylik_taksit_toplami"] / aylik_gelir) * 100,
                1,
            )

    return response


@router.get("/sirket")
async def sirket_dashboard(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Sirket kullanicisi icin ozet dashboard metriklerini doner."""
    await set_rls_context(user_id, db)
    workspace = await get_workspace(user_id, db)
    ws_id = workspace["id"]

    response: Dict[str, Any] = {
        "bekleyen_tahsilat": 0,
        "bekleyen_fatura_sayisi": 0,
        "gecikmis_tahsilat": 0,
        "gecikmis_fatura_sayisi": 0,
        "aylik_gider_toplami": 0,
        "kasa_bakiyesi": 0,
        "nakit_acigi_riski": False,
        "gecikme_uyarilari": [],
        "aylik_cashflow": [],
        "bu_hafta_odemeler": [],
    }

    faturalar_id = await get_table_id(ws_id, "faturalar", db)
    if faturalar_id:
        response["bekleyen_tahsilat"] = await sum_column(
            faturalar_id,
            "tutar",
            db,
            "AND data->>'durum' IN ('Bekliyor', 'Kısmi Ödendi')",
        )
        response["bekleyen_fatura_sayisi"] = await count_rows(
            faturalar_id,
            db,
            "AND data->>'durum' IN ('Bekliyor', 'Kısmi Ödendi')",
        )
        response["gecikmis_tahsilat"] = await sum_column(
            faturalar_id,
            "tutar",
            db,
            "AND data->>'durum' = 'Gecikmiş'",
        )
        response["gecikmis_fatura_sayisi"] = await count_rows(
            faturalar_id,
            db,
            "AND data->>'durum' = 'Gecikmiş'",
        )

        gecikme_rows = await db.execute(
            text(
                """
                SELECT data->>'musteri_adi', data->>'tutar', data->>'vade_tarihi', data->>'durum'
                FROM user_rows
                WHERE table_id = :tid AND is_deleted = FALSE
                AND data->>'durum' IN ('Bekliyor', 'Kısmi Ödendi', 'Gecikmiş')
                ORDER BY (data->>'vade_tarihi')::date ASC
                LIMIT 5
                """
            ),
            {"tid": faturalar_id},
        )
        for row in gecikme_rows.fetchall():
            try:
                vade = date.fromisoformat(row[2]) if row[2] else date.today()
                gecikme_gun = (date.today() - vade).days
                if gecikme_gun <= 0 and row[3] != "Gecikmiş":
                    continue
                risk = "kritik" if gecikme_gun > 30 else ("yuksek" if gecikme_gun > 14 else "orta")
                response["gecikme_uyarilari"].append(
                    {
                        "musteri": row[0] or "Musteri",
                        "tutar": float(row[1] or 0),
                        "vade_tarihi": row[2],
                        "gecikme_gunu": max(0, gecikme_gun),
                        "risk": risk,
                    }
                )
            except Exception:
                pass

    sabit_id = await get_table_id(ws_id, "sabit_giderler", db)
    if sabit_id:
        response["aylik_gider_toplami"] += await sum_column(
            sabit_id,
            "aylik_tutar",
            db,
            "AND data->>'durum' = 'Aktif'",
        )

        hafta_rows = await db.execute(
            text(
                """
                SELECT data->>'gider_adi', data->>'aylik_tutar', data->>'odeme_gunu'
                FROM user_rows
                WHERE table_id = :tid AND is_deleted = FALSE
                AND data->>'durum' = 'Aktif'
                AND (data->>'odeme_gunu')::int BETWEEN :today_day AND :week_end
                ORDER BY (data->>'odeme_gunu')::int ASC
                LIMIT 5
                """
            ),
            {
                "tid": sabit_id,
                "today_day": date.today().day,
                "week_end": min(date.today().day + 7, 31),
            },
        )
        for row in hafta_rows.fetchall():
            response["bu_hafta_odemeler"].append(
                {
                    "gider_adi": row[0],
                    "tutar": float(row[1] or 0),
                    "odeme_gunu": row[2],
                    "kategori": "Sabit Gider",
                }
            )

    personel_id = await get_table_id(ws_id, "personel", db)
    if personel_id:
        personel_rows = await db.execute(
            text(
                """
                SELECT data->>'ad_soyad', data->>'brut_maas', data->>'durum'
                FROM user_rows
                WHERE table_id = :tid AND is_deleted = FALSE
                """
            ),
            {"tid": personel_id},
        )
        toplam_personel = 0.0
        for row in personel_rows.fetchall():
            if row[2] == "Ayrıldı":
                continue
            toplam_personel += float(row[1] or 0)

        response["aylik_gider_toplami"] += toplam_personel
        if toplam_personel > 0:
            response["bu_hafta_odemeler"].append(
                {
                    "gider_adi": "Personel Maaslari",
                    "tutar": toplam_personel,
                    "odeme_gunu": 1,
                    "kategori": "Personel",
                }
            )

    nakit_id = await get_table_id(ws_id, "nakit_akisi", db)
    if nakit_id:
        cashflow_rows = await db.execute(
            text(
                """
                SELECT data
                FROM user_rows
                WHERE table_id = :tid AND is_deleted = FALSE
                ORDER BY (data->>'tarih')::date ASC NULLS LAST
                """
            ),
            {"tid": nakit_id},
        )
        monthly_aggregate: Dict[str, Dict[str, float]] = {}
        kasa = 0.0

        for (raw_data,) in cashflow_rows.fetchall():
            data = raw_data if isinstance(raw_data, dict) else {}
            tutar = float(data.get("tutar", 0) or 0)
            tarih = str(data.get("tarih", "") or "")
            ay_key = tarih[:7] if len(tarih) >= 7 else "Belirsiz"
            if ay_key not in monthly_aggregate:
                monthly_aggregate[ay_key] = {"tahsilat": 0.0, "gider": 0.0}

            if str(data.get("tur", "") or "") == "Giriş":
                monthly_aggregate[ay_key]["tahsilat"] += tutar
                if parse_bool(data.get("gerceklesti")):
                    kasa += tutar
            else:
                monthly_aggregate[ay_key]["gider"] += tutar
                if parse_bool(data.get("gerceklesti")):
                    kasa -= tutar

        response["kasa_bakiyesi"] = round(kasa, 2)
        response["nakit_acigi_riski"] = kasa < response["aylik_gider_toplami"]
        response["aylik_cashflow"] = [
            {
                "ay": ay,
                "tahsilat": round(values["tahsilat"], 2),
                "gider": round(values["gider"], 2),
                "net": round(values["tahsilat"] - values["gider"], 2),
            }
            for ay, values in sorted(monthly_aggregate.items())
        ][-6:]

    response["bu_hafta_odemeler"] = sorted(
        response["bu_hafta_odemeler"],
        key=lambda item: int(item.get("odeme_gunu", 99) or 99),
    )[:6]

    return response
