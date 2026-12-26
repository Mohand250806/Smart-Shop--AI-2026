"""Interactive helper for connecting SMART SHOP to local PostgreSQL 18 without modifying server auth."""

import getpass
from pathlib import Path
from urllib.parse import quote_plus

import psycopg
from psycopg import sql
from sqlalchemy import create_engine, text

from alembic import command
from alembic.config import Config


def main() -> None:
    backend_dir = Path(__file__).resolve().parent
    env_path = backend_dir / ".env"

    print("=== SMART SHOP PostgreSQL Setup Helper ===")
    host = input("PostgreSQL host [localhost]: ").strip() or "localhost"
    port = input("PostgreSQL port [5432]: ").strip() or "5432"
    user = input("PostgreSQL username [postgres]: ").strip() or "postgres"
    password = getpass.getpass("PostgreSQL password: ")
    db_name = input("Target database name [smart_shop]: ").strip() or "smart_shop"

    # Connect to default 'postgres' database first to ensure target database exists
    admin_dsn = f"host={host} port={port} dbname=postgres user={user} password={password}"
    with psycopg.connect(admin_dsn, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
            if not cur.fetchone():
                cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(db_name)))
                print(f"Created database '{db_name}'.")
            else:
                print(f"Database '{db_name}' already exists.")

    encoded_user = quote_plus(user)
    encoded_pw = quote_plus(password)
    database_url = f"postgresql+psycopg://{encoded_user}:{encoded_pw}@{host}:{port}/{db_name}"

    # Verify SQLAlchemy connection
    engine = create_engine(database_url, pool_pre_ping=True)
    with engine.connect() as conn:
        version = conn.execute(text("SELECT version()")).scalar_one()
    print(f"Connected successfully: {version}")

    # Write backend/.env preserving example structure
    example_text = (backend_dir / ".env.example").read_text(encoding="utf-8")
    updated_lines = []
    for line in example_text.splitlines():
        if line.startswith("DATABASE_URL="):
            updated_lines.append(f"DATABASE_URL={database_url}")
        else:
            updated_lines.append(line)
    env_path.write_text("\n".join(updated_lines) + "\n", encoding="utf-8")
    print(f"Saved configuration to {env_path}")

    # Run Alembic migrations
    alembic_cfg = Config(str(backend_dir / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    command.upgrade(alembic_cfg, "head")
    print("Alembic migrations applied to head.")


if __name__ == "__main__":
    main()
