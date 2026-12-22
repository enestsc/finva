"""
Onboarding API Endpoint'leri
-----------------------------
POST /api/onboarding/setup → Workspace + tablolar oluştur, demo veriler yükle
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from pydantic import BaseModel
from typing import List, Optional
import uuid
import json
from datetime import date, timedelta

from app.core.database import get_db
from app.agents.schema_cache import update_schema_cache
from app.middleware.rls import get_current_user_id, set_rls_context
from app.models.workspace import Workspace
from app.tools.finance_calc import local_today

router = APIRouter()


# ─── Pydantic Şemaları ────────────────────────────────────────────────────────

class OnboardingSetupRequest(BaseModel):
    category: str           # "bireysel" | "sirket"
    modules: List[str]      # ["borc_takibi", "yatirim", ...]
    company_name: Optional[str] = None
    load_demo_data: bool = False


class OnboardingSetupResponse(BaseModel):
    workspace_id: str
    redirect: str
    message: str


EXPENSE_CATEGORIES = ["Market", "Faturalar", "Yemek", "Abonelik", "Ulaşım", "Kira", "Sağlık", "Eğlence", "Maaş", "Diğer"]

# ─── Onboarding Template Verileri (DB'ye yüklü olmak yerine inline) ──────────

TEMPLATES = {
    "bireysel": {
        "borc_takibi": {
            "display_name": "Borç & Kredi Takibi",
            "tables": [
                {
                    "name": "krediler",
                    "display_name": "Kredilerim",
                    "icon": "🏦",
                    "color": "#1A56DB",
                    "columns": [
                        {"name": "banka", "display_name": "Banka", "data_type": "text", "is_required": True, "is_primary": True, "position": 0},
                        {"name": "kredi_turu", "display_name": "Kredi Türü", "data_type": "select", "options": ["Konut", "Taşıt", "İhtiyaç", "Esnaf", "Diğer"], "position": 1},
                        {"name": "anapara", "display_name": "Anapara (₺)", "data_type": "currency", "is_required": True, "position": 2},
                        {"name": "aylik_faiz_orani", "display_name": "Aylık Faiz (%)", "data_type": "percentage", "is_required": True, "position": 3},
                        {"name": "vade_ay", "display_name": "Vade (Ay)", "data_type": "integer", "position": 4},
                        {"name": "kalan_taksit", "display_name": "Kalan Taksit", "data_type": "integer", "position": 5},
                        {"name": "aylik_taksit", "display_name": "Aylık Taksit (₺)", "data_type": "currency", "position": 6},
                        {"name": "kalan_bakiye", "display_name": "Kalan Bakiye (₺)", "data_type": "currency", "position": 7},
                        {"name": "odeme_gunu", "display_name": "Ödeme Günü", "data_type": "integer", "position": 8},
                        {"name": "durum", "display_name": "Durum", "data_type": "select", "options": ["Aktif", "Ödendi", "Gecikmiş"], "position": 9},
                    ]
                },
                {
                    "name": "kredi_kartlari",
                    "display_name": "Kredi Kartlarım",
                    "icon": "💳",
                    "color": "#7C3AED",
                    "columns": [
                        {"name": "kart_adi", "display_name": "Kart Adı", "data_type": "text", "is_required": True, "is_primary": True, "position": 0},
                        {"name": "banka", "display_name": "Banka", "data_type": "text", "position": 1},
                        {"name": "limit", "display_name": "Limit (₺)", "data_type": "currency", "position": 2},
                        {"name": "guncel_borc", "display_name": "Güncel Borç (₺)", "data_type": "currency", "position": 3},
                        {"name": "asgari_odeme", "display_name": "Asgari Ödeme (₺)", "data_type": "currency", "position": 5},
                        {"name": "hesap_kesim_gunu", "display_name": "Hesap Kesim Günü (1-31)", "data_type": "integer", "position": 6},
                        {"name": "son_odeme_gunu", "display_name": "Son Ödeme Günü (1-31)", "data_type": "integer", "position": 7},
                    ]
                }
            ]
        },
        "yatirim": {
            "display_name": "Yatırım Portföyü",
            "tables": [
                {
                    "name": "portfoy",
                    "display_name": "Portföyüm",
                    "icon": "📈",
                    "color": "#059669",
                    "columns": [
                        {"name": "varlik_adi", "display_name": "Varlık Adı", "data_type": "text", "is_required": True, "is_primary": True, "position": 0},
                        {"name": "varlik_turu", "display_name": "Tür", "data_type": "select", "options": ["Hisse", "Kripto", "Döviz", "Altın", "Fon", "Tahvil"], "position": 1},
                        {"name": "miktar", "display_name": "Miktar/Lot", "data_type": "decimal", "position": 2},
                        {"name": "alis_fiyati", "display_name": "Alış Fiyatı", "data_type": "currency", "position": 3},
                        {"name": "guncel_fiyat", "display_name": "Güncel Fiyat", "data_type": "currency", "position": 4},
                        {"name": "toplam_maliyet", "display_name": "Toplam Maliyet (₺)", "data_type": "currency", "position": 5},
                        {"name": "guncel_deger", "display_name": "Güncel Değer (₺)", "data_type": "currency", "position": 6},
                        {"name": "kar_zarar", "display_name": "Kar/Zarar (₺)", "data_type": "currency", "position": 7},
                    ]
                }
            ]
        },
        "butce": {
            "display_name": "Kişisel Bütçe",
            "tables": [
                {
                    "name": "gelir_gider",
                    "display_name": "Gelir & Giderler",
                    "icon": "💰",
                    "color": "#D97706",
                    "columns": [
                        {"name": "aciklama", "display_name": "Açıklama", "data_type": "text", "is_required": True, "is_primary": True, "position": 0},
                        {"name": "tur", "display_name": "Tür", "data_type": "select", "options": ["Gelir", "Gider"], "position": 1},
                        {"name": "kategori", "display_name": "Kategori", "data_type": "select", "options": EXPENSE_CATEGORIES, "position": 2},
                        {"name": "tutar", "display_name": "Tutar (₺)", "data_type": "currency", "is_required": True, "position": 3},
                        {"name": "tarih", "display_name": "Tarih", "data_type": "date", "position": 4},
                        {"name": "tekrar", "display_name": "Tekrar", "data_type": "select", "options": ["Tek Seferlik", "Aylık", "Yıllık"], "position": 5},
                        {"name": "odeme_kaynagi", "display_name": "Banka / Kart", "data_type": "text", "position": 6},
                        {"name": "bakiyeye_isle", "display_name": "Hesap bakiyesine / kart borcuna işle", "data_type": "boolean", "position": 7},
                    ]
                },
                {
                    "name": "banka_hesaplari",
                    "display_name": "Banka Hesapları",
                    "icon": "🏛️",
                    "color": "#0891B2",
                    "columns": [
                        {"name": "banka", "display_name": "Banka", "data_type": "text", "is_required": True, "is_primary": True, "position": 0},
                        {"name": "hesap_adi", "display_name": "Hesap Adı", "data_type": "text", "position": 1},
                        {"name": "hesap_turu", "display_name": "Hesap Türü", "data_type": "select", "options": ["Vadesiz", "Vadeli", "Döviz", "Nakit"], "position": 2},
                        {"name": "bakiye", "display_name": "Bakiye (₺)", "data_type": "currency", "is_required": True, "position": 3},
                    ]
                },
                {
                    "name": "abonelikler",
                    "display_name": "Abonelikler",
                    "icon": "🔁",
                    "color": "#DC2626",
                    "columns": [
                        {"name": "ad", "display_name": "Abonelik", "data_type": "text", "is_required": True, "is_primary": True, "position": 0},
                        {"name": "aylik_tutar", "display_name": "Aylık Tutar (₺)", "data_type": "currency", "is_required": True, "position": 1},
                        {"name": "odeme_gunu", "display_name": "Ödeme Günü (1-31)", "data_type": "integer", "position": 2},
                        {"name": "son_kullanim", "display_name": "En Son Ne Zaman Kullandın?", "data_type": "date", "position": 3},
                        {"name": "durum", "display_name": "Durum", "data_type": "select", "options": ["Aktif", "İptal"], "position": 4},
                    ]
                }
            ]
        }
    },
    "sirket": {
        "faturalar": {
            "display_name": "Fatura & Tahsilat",
            "tables": [
                {
                    "name": "faturalar",
                    "display_name": "Faturalar",
                    "icon": "🧾",
                    "color": "#1A56DB",
                    "columns": [
                        {"name": "musteri_adi", "display_name": "Müşteri Adı", "data_type": "text", "is_required": True, "is_primary": True, "position": 0},
                        {"name": "fatura_no", "display_name": "Fatura No", "data_type": "text", "position": 1},
                        {"name": "tutar", "display_name": "Tutar (₺)", "data_type": "currency", "is_required": True, "position": 2},
                        {"name": "kdv_dahil", "display_name": "KDV Dahil mi?", "data_type": "boolean", "position": 3},
                        {"name": "vade_tarihi", "display_name": "Vade Tarihi", "data_type": "date", "position": 4},
                        {"name": "durum", "display_name": "Durum", "data_type": "select", "options": ["Bekliyor", "Kısmi Ödendi", "Ödendi", "Gecikmiş"], "position": 5},
                    ]
                }
            ]
        },
        "nakit_akisi": {
            "display_name": "Nakit Akışı",
            "tables": [
                {
                    "name": "nakit_akisi",
                    "display_name": "Nakit Akışı",
                    "icon": "💹",
                    "color": "#059669",
                    "columns": [
                        {"name": "aciklama", "display_name": "Açıklama", "data_type": "text", "is_required": True, "is_primary": True, "position": 0},
                        {"name": "tur", "display_name": "Tür", "data_type": "select", "options": ["Giriş", "Çıkış"], "position": 1},
                        {"name": "tutar", "display_name": "Tutar (₺)", "data_type": "currency", "is_required": True, "position": 2},
                        {"name": "tarih", "display_name": "Tarih", "data_type": "date", "position": 3},
                        {"name": "kategori", "display_name": "Kategori", "data_type": "text", "position": 4},
                        {"name": "gerceklesti", "display_name": "Gerçekleşti mi?", "data_type": "boolean", "position": 5},
                    ]
                }
            ]
        },
        "personel": {
            "display_name": "Personel & Maaş",
            "tables": [
                {
                    "name": "personel",
                    "display_name": "Personel",
                    "icon": "👥",
                    "color": "#7C3AED",
                    "columns": [
                        {"name": "ad_soyad", "display_name": "Ad Soyad", "data_type": "text", "is_required": True, "is_primary": True, "position": 0},
                        {"name": "pozisyon", "display_name": "Pozisyon", "data_type": "text", "position": 1},
                        {"name": "brut_maas", "display_name": "Brüt Maaş (₺)", "data_type": "currency", "is_required": True, "position": 2},
                        {"name": "ise_baslama", "display_name": "İşe Başlama", "data_type": "date", "position": 3},
                        {"name": "durum", "display_name": "Durum", "data_type": "select", "options": ["Aktif", "İzinde", "Ayrıldı"], "position": 4},
                    ]
                }
            ]
        },
        "sabit_giderler": {
            "display_name": "Sabit Giderler",
            "tables": [
                {
                    "name": "sabit_giderler",
                    "display_name": "Sabit Giderler",
                    "icon": "📦",
                    "color": "#D97706",
                    "columns": [
                        {"name": "gider_adi", "display_name": "Gider Adı", "data_type": "text", "is_required": True, "is_primary": True, "position": 0},
                        {"name": "kategori", "display_name": "Kategori", "data_type": "select", "options": ["Kira", "Fatura", "Sigorta", "Yazılım", "Diğer"], "position": 1},
                        {"name": "aylik_tutar", "display_name": "Aylık Tutar (₺)", "data_type": "currency", "is_required": True, "position": 2},
                        {"name": "odeme_gunu", "display_name": "Ödeme Günü", "data_type": "integer", "position": 3},
                        {"name": "durum", "display_name": "Durum", "data_type": "select", "options": ["Aktif", "Pasif"], "position": 4},
                    ]
                }
            ]
        }
    }
}


# Demo dates were authored relative to this day; they are shifted to "today" on load
# so that due dates and cash-flow projections never look stale.
DEMO_ANCHOR_DATE = date(2026, 5, 19)
DEMO_SHIFTED_FIELDS = ("baslangic_tarihi", "bitis_tarihi", "son_odeme_tarihi", "tarih", "vade_tarihi")


def shift_demo_dates(row: dict) -> dict:
    offset: timedelta = local_today() - DEMO_ANCHOR_DATE
    return {
        key: (date.fromisoformat(value) + offset).isoformat() if key in DEMO_SHIFTED_FIELDS else value
        for key, value in row.items()
    }


async def add_column_from_config(
    col: dict, table_id: str, workspace_id: str, user_id: str, db: AsyncSession
) -> None:
    options = col.get("options")
    await db.execute(
        text("""
            INSERT INTO user_columns
            (table_id, workspace_id, user_id, name, display_name, data_type,
             is_required, is_primary, options, position)
            VALUES
            (:table_id, :ws_id, :user_id, :name, :display_name, :data_type,
             :is_required, :is_primary, cast(:options as jsonb), :position)
        """),
        {
            "table_id": table_id,
            "ws_id": workspace_id,
            "user_id": user_id,
            "name": col["name"],
            "display_name": col["display_name"],
            "data_type": col["data_type"],
            "is_required": col.get("is_required", False),
            "is_primary": col.get("is_primary", False),
            "options": json.dumps(options, ensure_ascii=False) if options else None,
            "position": col.get("position", 0),
        },
    )


async def create_table_from_config(
    config: dict, workspace_id: str, user_id: str, db: AsyncSession
) -> str:
    result = await db.execute(
        text("""
            INSERT INTO user_tables (workspace_id, user_id, name, display_name, icon, color, is_system)
            VALUES (:ws_id, :user_id, :name, :display_name, :icon, :color, TRUE)
            RETURNING id
        """),
        {
            "ws_id": workspace_id,
            "user_id": user_id,
            "name": config["name"],
            "display_name": config["display_name"],
            "icon": config.get("icon", "📊"),
            "color": config.get("color", "#1A56DB"),
        },
    )
    table_id = str(result.scalar_one())
    for col in config.get("columns", []):
        await add_column_from_config(col, table_id, workspace_id, user_id, db)
    return table_id


async def ensure_personal_tables(workspace_id: str, user_id: str, db: AsyncSession) -> bool:
    """Eksik bireysel tablo ve kolonlari ekler (eski hesaplar icin de). Idempotent."""
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtext(:ws_id))"), {"ws_id": workspace_id}
    )
    changed = False
    for module in TEMPLATES["bireysel"].values():
        for config in module["tables"]:
            found = await db.execute(
                text("SELECT id FROM user_tables WHERE workspace_id = :ws AND user_id = :uid AND name = :name LIMIT 1"),
                {"ws": workspace_id, "uid": user_id, "name": config["name"]},
            )
            table_id = found.scalar()
            if table_id is None:
                await create_table_from_config(config, workspace_id, user_id, db)
                changed = True
                continue
            existing = await db.execute(
                text("SELECT name FROM user_columns WHERE table_id = :tid"), {"tid": str(table_id)}
            )
            names = {row[0] for row in existing.fetchall()}
            for col in config["columns"]:
                if col["name"] not in names:
                    await add_column_from_config(col, str(table_id), workspace_id, user_id, db)
                    changed = True
                elif col["name"] == "kategori":
                    await db.execute(
                        text("UPDATE user_columns SET options = cast(:options as jsonb) WHERE table_id = :tid AND name = 'kategori' AND NOT COALESCE(options, '[]'::jsonb) @> cast(:options as jsonb)"),
                        {"tid": str(table_id), "options": json.dumps(col["options"], ensure_ascii=False)},
                    )
    return changed


DEMO_CURRENT_TABLES = ("gelir_gider", "banka_hesaplari", "abonelikler")


def demo_expenses(today: date) -> list[dict]:
    """Bu ay (bugune kadar) ve gecen ay icin ornek gelir/gider satirlari."""
    this_month = today.replace(day=1)
    last_month = (this_month - timedelta(days=1)).replace(day=1)
    plan = [
        (1, "Kira", "Kira", 18000, "Akbank"),
        (2, "Market alışverişi", "Market", 2450, "Akbank Axess"),
        (5, "Elektrik faturası", "Faturalar", 860, "İş Bankası"),
        (7, "Akşam yemeği", "Yemek", 940, "Garanti Bonus"),
        (9, "Akaryakıt", "Ulaşım", 1900, "Akbank Axess"),
        (12, "Market alışverişi", "Market", 3120, "Akbank Axess"),
        (14, "Kahve", "Yemek", 180, "Nakit"),
        (3, "Spor salonu", "Abonelik", 450, "Garanti Bonus"),
        (8, "Netflix", "Abonelik", 230, "Garanti Bonus"),
        (20, "Bulut depolama", "Abonelik", 130, "Garanti Bonus"),
        (18, "Eczane", "Sağlık", 520, "İş Bankası"),
        (20, "Doğalgaz faturası", "Faturalar", 1340, "İş Bankası"),
        (24, "Sinema", "Eğlence", 420, "Garanti Bonus"),
        (27, "Taksi", "Ulaşım", 320, "Nakit"),
    ]
    rows = []
    for start, factor in ((last_month, 1.06), (this_month, 1.0)):
        rows.append({"aciklama": "Maaş", "tur": "Gelir", "kategori": "Maaş", "tutar": 75000,
                     "tarih": start.isoformat(), "tekrar": "Aylık"})
        for day, title, category, amount, source in plan:
            when = start.replace(day=day)
            if when <= today:
                rows.append({"aciklama": title, "tur": "Gider", "kategori": category,
                             "tutar": round(amount * factor), "tarih": when.isoformat(),
                             "tekrar": "Tek Seferlik", "odeme_kaynagi": source})
    return rows


@router.post("/setup", response_model=OnboardingSetupResponse, status_code=status.HTTP_201_CREATED)
async def setup_onboarding(
    req: OnboardingSetupRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    Workspace, tablolar ve kolonları oluşturur.
    Demo veri isteği varsa örnek satırlar ekler.
    """
    # Kategori doğrulama
    if req.category not in ("bireysel", "sirket"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Geçersiz kategori. 'bireysel' veya 'sirket' olmalıdır.",
        )

    await set_rls_context(user_id, db)

    # Mevcut workspace kontrolü
    existing_ws = await db.execute(
        select(Workspace).where(Workspace.user_id == user_id)
    )
    if existing_ws.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bu kullanıcının zaten bir çalışma alanı var.",
        )

    # 1. Workspace oluştur
    workspace = Workspace(
        user_id=uuid.UUID(user_id),
        name=f"{req.company_name or 'Ana'} Çalışma Alanı",
        category=req.category,
        active_modules=req.modules,
        company_name=req.company_name,
    )
    db.add(workspace)
    await db.flush()  # workspace.id üret

    # 2. Tablolari olustur. Bireysel alanlar her zaman tum tablolari alir.
    if req.category == "bireysel":
        await ensure_personal_tables(str(workspace.id), user_id, db)
    else:
        for module_key in req.modules:
            module_template = TEMPLATES["sirket"].get(module_key)
            if not module_template:
                continue  # Bilinmeyen modül → atla
            for table_config in module_template["tables"]:
                await create_table_from_config(table_config, str(workspace.id), user_id, db)

    # 3. Hoş geldiniz bildirimi
    await db.execute(
        text("""
            INSERT INTO notifications (user_id, workspace_id, type, title, body, priority)
            VALUES (:user_id, :ws_id, 'welcome', :title, :body, 'normal')
        """),
        {
            "user_id": user_id,
            "ws_id": str(workspace.id),
            "title": "Finva'ya Hoş Geldiniz! 🎉",
            "body": "Ajanınız hazır. Ajan panelinden finansal sorularınızı sorabilirsiniz.",
        }
    )

    # 4. Demo veri yükleme
    if req.load_demo_data and req.category == "bireysel":
        # Oluşturulan tabloları bul
        tables_result = await db.execute(
            text("SELECT id, name FROM user_tables WHERE workspace_id = :ws_id"),
            {"ws_id": str(workspace.id)}
        )
        table_map = {row[1]: str(row[0]) for row in tables_result.fetchall()}

        DEMO_ROWS = {
            "krediler": [
                {"banka": "Akbank", "kredi_turu": "Konut", "anapara": 1500000, "kalan_bakiye": 1240000,
                 "aylik_faiz_orani": 2.89, "aylik_taksit": 12450, "vade_ay": 120, "kalan_taksit": 100,
                 "baslangic_tarihi": "2023-04-01", "bitis_tarihi": "2033-04-01", "odeme_gunu": 15, "durum": "Aktif"},
                {"banka": "Garanti BBVA", "kredi_turu": "Taşıt", "anapara": 450000, "kalan_bakiye": 285000,
                 "aylik_faiz_orani": 3.25, "aylik_taksit": 11800, "vade_ay": 36, "kalan_taksit": 24,
                 "baslangic_tarihi": "2024-01-01", "bitis_tarihi": "2027-01-01", "odeme_gunu": 1, "durum": "Aktif"},
            ],
            "kredi_kartlari": [
                {"kart_adi": "Akbank Axess", "banka": "Akbank", "limit": 60000, "guncel_borc": 14250,
                 "asgari_odeme": 1425, "hesap_kesim_gunu": 26, "son_odeme_gunu": 5, "durum": "Aktif"},
                {"kart_adi": "Garanti Bonus", "banka": "Garanti BBVA", "limit": 45000, "guncel_borc": 8900,
                 "asgari_odeme": 890, "hesap_kesim_gunu": 2, "son_odeme_gunu": 12, "durum": "Aktif"},
            ],
            "portfoy": [
                {"varlik_adi": "THYAO", "varlik_turu": "Hisse", "miktar": 1500,
                 "alis_fiyati": 235.40, "guncel_fiyat": 312.80, "toplam_maliyet": 353100, "guncel_deger": 469200},
                {"varlik_adi": "BIST100 ETF", "varlik_turu": "Fon", "miktar": 2000,
                 "alis_fiyati": 180.00, "guncel_fiyat": 210.50, "toplam_maliyet": 360000, "guncel_deger": 421000},
                {"varlik_adi": "Gram Altın", "varlik_turu": "Altın", "miktar": 25,
                 "alis_fiyati": 2800.00, "guncel_fiyat": 3450.00, "toplam_maliyet": 70000, "guncel_deger": 86250},
                {"varlik_adi": "USD", "varlik_turu": "Döviz", "miktar": 3000,
                 "alis_fiyati": 28.50, "guncel_fiyat": 38.90, "toplam_maliyet": 85500, "guncel_deger": 116700},
                {"varlik_adi": "BTC", "varlik_turu": "Kripto", "miktar": 0.15,
                 "alis_fiyati": 1800000, "guncel_fiyat": 2650000, "toplam_maliyet": 270000, "guncel_deger": 397500},
            ],
            "gelir_gider": demo_expenses(local_today()),
            "banka_hesaplari": [
                {"banka": "Akbank", "hesap_adi": "Maaş hesabı", "hesap_turu": "Vadesiz", "bakiye": 38450},
                {"banka": "Garanti BBVA", "hesap_adi": "Birikim", "hesap_turu": "Vadeli", "bakiye": 125000},
                {"banka": "İş Bankası", "hesap_adi": "Günlük", "hesap_turu": "Vadesiz", "bakiye": 7820},
            ],
            "abonelikler": [
                {"ad": "Netflix", "aylik_tutar": 230, "odeme_gunu": 8, "son_kullanim": (local_today() - timedelta(days=3)).isoformat(), "durum": "Aktif"},
                {"ad": "Spor salonu", "aylik_tutar": 450, "odeme_gunu": 3, "son_kullanim": (local_today() - timedelta(days=95)).isoformat(), "durum": "Aktif"},
                {"ad": "Bulut depolama", "aylik_tutar": 130, "odeme_gunu": 20, "son_kullanim": (local_today() - timedelta(days=70)).isoformat(), "durum": "Aktif"},
            ],
        }
        await db.execute(
            text("""UPDATE workspaces SET settings = COALESCE(settings, '{}'::jsonb) || '{"aylik_butce": 45000}'::jsonb WHERE id = :ws_id"""),
            {"ws_id": str(workspace.id)},
        )

        for table_name, rows in DEMO_ROWS.items():
            tid = table_map.get(table_name)
            if not tid:
                continue
            for row_data in rows:
                await db.execute(
                    text("""
                        INSERT INTO user_rows (table_id, workspace_id, user_id, data)
                        VALUES (:tid, :ws_id, :uid, cast(:data as jsonb))
                    """),
                    {
                        "tid": tid,
                        "ws_id": str(workspace.id),
                        "uid": user_id,
                        "data": json.dumps(row_data if table_name in DEMO_CURRENT_TABLES else shift_demo_dates(row_data), ensure_ascii=False),
                    }
                )

    if req.load_demo_data and req.category == "sirket":
        tables_result = await db.execute(
            text("SELECT id, name FROM user_tables WHERE workspace_id = :ws_id"),
            {"ws_id": str(workspace.id)}
        )
        table_map = {row[1]: str(row[0]) for row in tables_result.fetchall()}

        sirket_demo_rows = {
            "faturalar": [
                {"musteri_adi": "Özkan Giyim A.Ş.", "fatura_no": "FTR-2026-0124", "tutar": 105000, "kdv_dahil": True, "vade_tarihi": "2026-05-31", "durum": "Bekliyor"},
                {"musteri_adi": "Mavi Moda Ltd.", "fatura_no": "FTR-2026-0118", "tutar": 65040, "kdv_dahil": True, "vade_tarihi": "2026-05-10", "durum": "Gecikmiş"},
                {"musteri_adi": "Trendyol Mağazacılık", "fatura_no": "FTR-2026-0109", "tutar": 151200, "kdv_dahil": True, "vade_tarihi": "2026-04-25", "durum": "Gecikmiş"},
                {"musteri_adi": "Koton Perakende A.Ş.", "fatura_no": "FTR-2026-0098", "tutar": 258000, "kdv_dahil": True, "vade_tarihi": "2026-06-15", "durum": "Bekliyor"},
            ],
            "nakit_akisi": [
                {"aciklama": "Açılış Kasası", "tur": "Giriş", "tutar": 42000, "tarih": "2026-05-18", "kategori": "Kasa", "gerceklesti": True},
                {"aciklama": "Elektrik Ödemesi", "tur": "Çıkış", "tutar": 28000, "tarih": "2026-05-20", "kategori": "Fatura", "gerceklesti": False},
                {"aciklama": "Özkan Giyim Tahsilatı", "tur": "Giriş", "tutar": 105000, "tarih": "2026-05-31", "kategori": "Tahsilat", "gerceklesti": False},
                {"aciklama": "Koton Tahsilatı", "tur": "Giriş", "tutar": 258000, "tarih": "2026-06-15", "kategori": "Tahsilat", "gerceklesti": False},
                {"aciklama": "SGK Ödemesi", "tur": "Çıkış", "tutar": 52000, "tarih": "2026-06-23", "kategori": "Yasal", "gerceklesti": False},
            ],
            "personel": [
                {"ad_soyad": "Mehmet Kaya", "pozisyon": "Üretim Şefi", "brut_maas": 35000, "ise_baslama": "2018-03-01", "durum": "Aktif"},
                {"ad_soyad": "Ayşe Demir", "pozisyon": "Kalite Kontrol", "brut_maas": 28000, "ise_baslama": "2019-06-15", "durum": "Aktif"},
                {"ad_soyad": "Hasan Yıldız", "pozisyon": "Makine Operatörü", "brut_maas": 22000, "ise_baslama": "2020-09-01", "durum": "Aktif"},
                {"ad_soyad": "Fatma Şahin", "pozisyon": "Muhasebe", "brut_maas": 32000, "ise_baslama": "2019-01-15", "durum": "Aktif"},
                {"ad_soyad": "Ali Çelik", "pozisyon": "Satış Müdürü", "brut_maas": 42000, "ise_baslama": "2018-07-01", "durum": "Aktif"},
            ],
            "sabit_giderler": [
                {"gider_adi": "Fabrika Kirası", "kategori": "Kira", "aylik_tutar": 45000, "odeme_gunu": 1, "durum": "Aktif"},
                {"gider_adi": "Elektrik", "kategori": "Fatura", "aylik_tutar": 28000, "odeme_gunu": 15, "durum": "Aktif"},
                {"gider_adi": "Doğalgaz", "kategori": "Fatura", "aylik_tutar": 12000, "odeme_gunu": 15, "durum": "Aktif"},
                {"gider_adi": "Muhasebe Hizmeti", "kategori": "Diğer", "aylik_tutar": 8500, "odeme_gunu": 5, "durum": "Aktif"},
                {"gider_adi": "SGK İşveren Payı", "kategori": "Sigorta", "aylik_tutar": 52000, "odeme_gunu": 23, "durum": "Aktif"},
            ],
        }

        for table_name, rows in sirket_demo_rows.items():
            tid = table_map.get(table_name)
            if not tid:
                continue
            for row_data in rows:
                await db.execute(
                    text("""
                        INSERT INTO user_rows (table_id, workspace_id, user_id, data)
                        VALUES (:tid, :ws_id, :uid, cast(:data as jsonb))
                    """),
                    {
                        "tid": tid,
                        "ws_id": str(workspace.id),
                        "uid": user_id,
                        "data": json.dumps(shift_demo_dates(row_data), ensure_ascii=False),
                    }
                )

    await db.commit()
    await update_schema_cache(str(workspace.id), user_id, db)

    redirect_path = f"/{req.category}"
    return OnboardingSetupResponse(
        workspace_id=str(workspace.id),
        redirect=redirect_path,
        message="Çalışma alanınız başarıyla oluşturuldu.",
    )
