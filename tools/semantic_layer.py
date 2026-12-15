"""Check semantic definitions against the platform DDL."""

if not __package__:
    import _bootstrap

from app.retrieval.semantic_layer import main


if __name__ == "__main__":
    main()
