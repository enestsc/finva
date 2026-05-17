# Ajan: Scenario Simulator (Senaryo Simülatörü)

| Alan | Değer |
|------|-------|
| **Tip** | Saf Python — LLM YOK |
| **Python Araç** | `tools/portfolio_math.py` → `calculate_scenario()` |
| **Tetikleyen** | Orchestrator — "düşerse", "artarsa", "yükselirse", "what-if" ifadeleri tespit edildiğinde |
| **Yetki** | Okuma + Hesaplama |

## Desteklenen Senaryo Tipleri

```python
SENARYO_TIPLERI = {
    "varlik_degisim": {
        "tetikleyiciler": ["düşerse", "artarsa", "yükselirse", "%", "olursa"],
        "ornek": "BTC %20 düşerse portföyüm ne olur?",
        "tool": "calculate_scenario(varlik, degisim_pct, portfolio)"
    },
    "ekstra_odeme": {
        "tetikleyiciler": ["ekstra ödersem", "erken kapatsam", "fazladan ödersem"],
        "ornek": "Aylık 5000 TL ekstra ödersem kredi ne zaman kapanır?",
        "tool": "calculate_payoff_strategy(krediler, ekstra, strateji)"
    },
    "kur_degisim": {
        "tetikleyiciler": ["dolar olursa", "euro olursa", "kur", "TL olursa"],
        "ornek": "Dolar 42 TL olursa döviz varlığım ne olur?",
        "tool": "calculate_currency_scenario(pozisyonlar, yeni_kur)"
    },
    "nakit_projeksiyon": {
        "tetikleyiciler": ["nakit durumum", "ödeyebilir miyim", "açığa düşer miyim"],
        "ornek": "Önümüzdeki ay maaşları ödeyebilir miyim?",
        "tool": "calculate_cashflow_projection(tahsilatlar, odemeler, kasa)"
    }
}
```

## Seneryo Sonuç Formatı

```python
@dataclass
class ScenarioResult:
    senaryo_tipi: str
    girdi: dict              # Kullanıcının verdiği parametreler
    mevcut_durum: dict       # Şu anki değerler
    senaryo_durum: dict      # Değişim sonrası değerler
    fark: dict               # Delta (TL ve %)
    yorum: str               # Orchestrator'ın ekleyeceği Türkçe yorum
    grafik_data: list        # Frontend için before/after bar chart verisi
```

## Örnek Çıktı

```json
{
  "senaryo_tipi": "varlik_degisim",
  "girdi": { "varlik": "BTC", "degisim_pct": -20 },
  "mevcut_durum": {
    "btc_deger": 855000,
    "portfoy_toplam": 2176880
  },
  "senaryo_durum": {
    "btc_deger": 684000,
    "portfoy_toplam": 2005880
  },
  "fark": {
    "btc_deger_tl": -171000,
    "portfoy_etkisi_pct": -7.86
  },
  "grafik_data": [
    { "etiket": "Mevcut Portföy", "deger": 2176880 },
    { "etiket": "BTC -20% Sonrası", "deger": 2005880 }
  ]
}
```
