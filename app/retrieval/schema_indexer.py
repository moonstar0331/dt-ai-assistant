"""Build table and domain documents from the filtered catalog, never from user queries."""

from app.infrastructure.schema_repository import digest
from app.retrieval.schema_retrieval import SchemaRetriever


def schema_documents(layer):
    datasets = {item["table"]: item for domain in layer.domains.values() for item in domain["datasets"]}
    for domain in layer.catalog["domains"]:
        domain_id = domain["id"]
        labels = list(domain["title"].values()) + layer.domains.get(domain_id, {}).get("aliases", [])
        titles = []
        for table in domain["tables"]:
            name = table["name"]
            dataset = datasets.get(name, {})
            title = " ".join(value for lang, value in dataset.get("title", {}).items() if lang != "by")
            titles.append(f"{name} {title}")
            header = f"{name} {table['kind']} {title} {table.get('comment') or ''}"
            columns = []
            for field in table["columns"]:
                key = field["name"]
                label = dataset.get("fields", {}).get(key, {})
                meanings = " ".join(value for lang, value in label.items() if lang != "by")
                columns.append(f"{key} {field['type']} {meanings} {field.get('comment', '')}")
            # Bound the number of fields per passage so wide tables have multiple candidates.
            for start in range(0, max(1, len(columns)), 8):
                content = "\n".join([header, *columns[start:start + 8]])
                yield f"table:{name}:{start}", domain_id, name, content
        if titles:
            yield f"domain:{domain_id}", domain_id, None, "\n".join([*labels, *titles])


def schema_metadata(catalog):
    """The published facts. Their digest is the schema version that drafts and checks refer to."""
    return {"schemas": catalog["schemas"], "relations": catalog["relations"],
            "tables": {table["name"]: {**table, "domain": domain["id"]}
                       for domain in catalog["domains"] for table in domain["tables"]}}


def build_schema_index(schema, repository, encoder, source):
    """Encode only changed passages and publish a complete, source-specific snapshot."""
    catalog = schema.layer.catalog
    if catalog is None:
        return None
    metadata = schema_metadata(catalog)
    model = encoder.version
    cached = repository.vectors(source, model)
    entries = list(schema_documents(schema.layer))
    fingerprints = {key: digest([model, content]) for key, _, _, content in entries}
    pending = [(key, content) for key, _, _, content in entries
               if key not in cached or cached[key][0] != fingerprints[key]]
    if pending:
        vectors = encoder.encode([content for _, content in pending], "passage: ")
        for (key, _), vector in zip(pending, vectors, strict=True):
            cached[key] = (fingerprints[key], vector.cpu().numpy().tobytes())
    documents = {key: (fingerprints[key], content, cached[key][1]) for key, _, _, content in entries}
    passages = encoder.restore([documents[key][2] for key, _, _, _ in entries]) if entries else None
    retrieval = SchemaRetriever(schema, encoder, entries, passages)
    retrieval.version = repository.publish(source, metadata, model, documents)
    return retrieval
