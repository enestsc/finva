# Ajan: Schema Agent (Şema Yöneticisi)

| Alan | Değer |
|------|-------|
| **Tip** | Python + Redis — LLM YOK |
| **Tetikleyen** | user_tables veya user_columns INSERT/DELETE/UPDATE sonrası |
| **Yetki** | DB şema okuma + Redis yazma |

## Görev

Kullanıcı yeni tablo veya kolon eklediğinde/sildiğinde:
1. Redis cache'i invalidate et
2. Yeni şemayı formatla
3. Redis'e yaz (TTL: 1 saat)
4. Orchestrator bir sonraki sorguda güncel şemayı kullanır

## Uygulama

```python
# agents/schema_agent.py

async def update_schema_cache(workspace_id: str):
    tables = await db.execute("""
        SELECT t.id, t.name, t.display_name,
               c.name as col_name, c.display_name as col_label,
               c.data_type, c.is_required, c.is_primary, c.options
        FROM user_tables t
        JOIN user_columns c ON c.table_id = t.id
        WHERE t.workspace_id = :wid
        ORDER BY t.name, c.position
    """, {"wid": workspace_id})
    
    schema_text = format_schema(tables)
    await redis.setex(f"schema:{workspace_id}", 3600, schema_text)

def format_schema(tables) -> str:
    """Orchestrator system promptuna enjekte edilecek format."""
    grouped = group_by_table(tables)
    lines = ["=== KULLANICININ VERİTABANI TABLOLARI ==="]
    
    for table_name, cols in grouped.items():
        lines.append(f"\nTablo: {table_name} (display: {cols[0]['display_name']})")
        for col in cols:
            flags = []
            if col["is_required"]: flags.append("zorunlu")
            if col["is_primary"]: flags.append("başlık")
            opts = f" | seçenekler: {col['options']}" if col["options"] else ""
            flags_str = f" [{', '.join(flags)}]" if flags else ""
            lines.append(f"  - {col['col_name']} [{col['data_type']}{flags_str}]{opts}")
    
    lines.append("\nSQL sorgularında data->>'kolon_adi' veya (data->>'kolon_adi')::numeric kullan.")
    return "\n".join(lines)
```

## FastAPI Hook (Tablo/Kolon Değişiminde Tetikle)

```python
# api/tables.py

@router.post("/tables")
async def create_table(body: CreateTableRequest, user=Depends(get_current_user)):
    table = await db_create_table(body, user)
    await update_schema_cache(user.workspace_id)  # ← Schema Agent tetiklenir
    return table

@router.post("/tables/{table_id}/columns")
async def add_column(table_id: str, body: AddColumnRequest, user=Depends(get_current_user)):
    col = await db_add_column(table_id, body, user)
    await update_schema_cache(user.workspace_id)  # ← Schema Agent tetiklenir
    return col
```
