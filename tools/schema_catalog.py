"""Inspect the platform DDL with the schema catalog CLI."""

if not __package__:
    import _bootstrap

from app.infrastructure.schema_catalog import main


if __name__ == "__main__":
    main()
