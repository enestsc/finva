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
from app.middleware.rls import get_current_user_id
from app.models.workspace import Workspace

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
                        {"name": "son_odeme_tarihi", "display_name": "Son Ödeme Tarihi", "data_type": "date", "position": 4},
                        {"name": "asgari_odeme", "display_name": "Asgari Ödeme (₺)", "data_type": "currency", "position": 5},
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
                        {"name": "kategori", "display_name": "Kategori", "data_type": "select", "options": ["Maaş", "Kira", "Market", "Ulaşım", "Sağlık", "Eğlence", "Diğer"], "position": 2},
                        {"name": "tutar", "display_name": "Tutar (₺)", "data_type": "currency", "is_required": True, "position": 3},
                        {"name": "tarih", "display_name": "Tarih", "data_type": "date", "position": 4},
                        {"name": "tekrar", "display_name": "Tekrar", "data_type": "select", "options": ["Tek Seferlik", "Aylık", "Yıllık"], "position": 5},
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
    offset: timedelta = date.today() - DEMO_ANCHOR_DATE
    return {
        key: (date.fromisoformat(value) + offset).isoformat() if key in DEMO_SHIFTED_FIELDS else value
        for key, value in row.items()
    }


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

    # 2. Her modül için tabloları oluştur
    category_templates = TEMPLATES.get(req.category, {})
    for module_key in req.modules:
        module_template = category_templates.get(module_key)
        if not module_template:
            continue  # Bilinmeyen modül → atla

        for table_config in module_template["tables"]:
            # user_tables kaydı
            table_result = await db.execute(
                text("""
                    INSERT INTO user_tables (workspace_id, user_id, name, display_name, icon, color, is_system)
                    VALUES (:ws_id, :user_id, :name, :display_name, :icon, :color, TRUE)
                    RETURNING id
                """),
                {
                    "ws_id": str(workspace.id),
                    "user_id": user_id,
                    "name": table_config["name"],
                    "display_name": table_config["display_name"],
                    "icon": table_config.get("icon", "📊"),
                    "color": table_config.get("color", "#1A56DB"),
                }
            )
            table_id = table_result.scalar_one()

            # user_columns kayıtları
            for col in table_config.get("columns", []):
                options_json = json.dumps(col["options"], ensure_ascii=False) if "options" in col and col["options"] else None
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
                        "table_id": str(table_id),
                        "ws_id": str(workspace.id),
                        "user_id": user_id,
                        "name": col["name"],
                        "display_name": col["display_name"],
                        "data_type": col["data_type"],
                        "is_required": col.get("is_required", False),
                        "is_primary": col.get("is_primary", False),
                        "options": options_json,
                        "position": col.get("position", 0),
                    }
                )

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
            "body": "Ajanınız hazır. Sağ panelden finansal sorularınızı sorabilirsiniz.",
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
                 "baslangic_tarihi": "2023-04-01", "bitis_tarihi": "2033-04-01", "durum": "Aktif"},
                {"banka": "Garanti BBVA", "kredi_turu": "Taşıt", "anapara": 450000, "kalan_bakiye": 285000,
                 "aylik_faiz_orani": 3.25, "aylik_taksit": 11800, "vade_ay": 36, "kalan_taksit": 24,
                 "baslangic_tarihi": "2024-01-01", "bitis_tarihi": "2027-01-01", "durum": "Aktif"},
            ],
            "kredi_kartlari": [
                {"kart_adi": "Akbank Axess", "banka": "Akbank", "limit": 60000, "guncel_borc": 14250,
                 "asgari_odeme": 1425, "son_odeme_tarihi": "2026-06-05", "durum": "Aktif"},
                {"kart_adi": "Garanti Bonus", "banka": "Garanti BBVA", "limit": 45000, "guncel_borc": 8900,
                 "asgari_odeme": 890, "son_odeme_tarihi": "2026-06-12", "durum": "Aktif"},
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
            "gelir_gider": [
                {"aciklama": "Maaş", "tur": "Gelir", "kategori": "Maaş", "tutar": 45000,
                 "tarih": "2026-05-01", "tekrar": "Aylık"},
                {"aciklama": "Freelance Proje", "tur": "Gelir", "kategori": "Serbest Meslek", "tutar": 8500,
                 "tarih": "2026-05-10", "tekrar": "Değişken"},
                {"aciklama": "Market & Gıda", "tur": "Gider", "kategori": "Yaşam Giderleri", "tutar": 6500,
                 "tarih": "2026-05-01", "tekrar": "Aylık"},
                {"aciklama": "Kira", "tur": "Gider", "kategori": "Barınma", "tutar": 18000,
                 "tarih": "2026-05-01", "tekrar": "Aylık"},
                {"aciklama": "Ulaşım & Yakıt", "tur": "Gider", "kategori": "Ulaşım", "tutar": 3200,
                 "tarih": "2026-05-01", "tekrar": "Aylık"},
                {"aciklama": "Elektrik & Su & Doğalgaz", "tur": "Gider", "kategori": "Faturalar", "tutar": 2100,
                 "tarih": "2026-05-05", "tekrar": "Aylık"},
                {"aciklama": "Abonelikler (Netflix, Spotify vb.)", "tur": "Gider", "kategori": "Eğlence", "tutar": 850,
                 "tarih": "2026-05-10", "tekrar": "Aylık"},
            ],
        }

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
                        "data": json.dumps(shift_demo_dates(row_data), ensure_ascii=False),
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
