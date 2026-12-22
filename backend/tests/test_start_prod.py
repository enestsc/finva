from pathlib import Path

from scripts.start_prod import app_url


def test_pooler_username_keeps_project_suffix() -> None:
    url = app_url("postgresql://postgres.abcd:secret@host.pooler.example:5432/postgres", "p/+=@")
    assert url == "postgresql+asyncpg://finva_app.abcd:p%2F%2B%3D%40@host.pooler.example:5432/postgres"


def test_plain_username() -> None:
    assert app_url("postgresql+asyncpg://finva:x@db:5432/finva_db", "pw") == (
        "postgresql+asyncpg://finva_app:pw@db:5432/finva_db"
    )


def test_migration_names_start_with_their_revision() -> None:
    """start_prod reads the head from the file names."""
    for path in (Path(__file__).parent.parent / "alembic" / "versions").glob("[0-9]*.py"):
        assert f'revision = "{path.name.split("_", 1)[0]}"' in path.read_text().replace("'", '"').replace(": str", "")
