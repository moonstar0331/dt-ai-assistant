"""Check the approved scope against the platform DDL."""

if not __package__:
    import _bootstrap

from app.infrastructure.schema_scope import main


if __name__ == "__main__":
    main()
