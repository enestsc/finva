# Ajan: Debt Optimizer (Borç Optimizatörü)

| Alan | Değer |
|------|-------|
| **Tip** | Orchestrator sub-workflow — LLM + Python araçlar |
| **Python Araç** | `tools/amortization.py` → `calculate_payoff_strategy()` |
| **Tetikleyen** | Orchestrator — borç optimizasyonu sorusu tespit edildiğinde |
| **Yetki** | Okuma + Hesaplama + Öneri |

## İş Akışı

```
Kullanıcı: "20.000 TL ekstra param var, hangi krediyi kapatsam?"
                    │
                    ▼
1. SQL Agent: SELECT * FROM user_rows WHERE table_id = {krediler_id}
             ve durum = 'Aktif'
                    │
                    ▼
2. Math Agent: calculate_payoff_strategy(
     krediler=sql_result,
     ekstra_odeme=20000,
     strateji="avalanche"  # ve "snowball"
   )
                    │
                    ▼
3. Her iki strateji için:
   - Öncelik sırası
   - Toplam faiz tasarrufu (TL)
   - Kapanış tarihi farkı (ay)
                    │
                    ▼
4. Orchestrator: Sonuçları Türkçe karşılaştırma tablosuyla sunar
```

## Strateji Açıklamaları (Kullanıcıya Gösterilecek)

```python
STRATEJI_ACIKLAMALARI = {
    "avalanche": {
        "ad": "Çığ Stratejisi (Avalanche)",
        "kural": "En yüksek faiz oranlı krediyi önce kapat",
        "avantaj": "Toplam faiz yükünü maksimum azaltır",
        "dezavantaj": "İlk kapatma uzun sürebilir (büyük bakiyeler)"
    },
    "snowball": {
        "ad": "Kartopu Stratejisi (Snowball)",
        "kural": "En küçük bakiyeli krediyi önce kapat",
        "avantaj": "Hızlı 'kredi kapandı' motivasyonu sağlar",
        "dezavantaj": "Toplam faiz yükü avalanche'dan biraz fazla olabilir"
    }
}
```

## Amortisman Detayı

Kullanıcı belirli bir kredi hakkında detay isterse:
```python
# Math Agent çağrısı:
result = calculate_amortization_schedule(
    anapara=row["data"]["anapara"],
    aylik_faiz_orani=row["data"]["aylik_faiz_orani"],
    vade_ay=row["data"]["vade_ay"],
    baslangic_tarihi=date.fromisoformat(row["data"]["olusturma_tarihi"])
)
# result["schedule"] → tam taksit listesi (frontend tablosuna gider)
# result["aylik_taksit"] → doğrulama için
# result["toplam_faiz"] → faiz yükü bilgisi
```
