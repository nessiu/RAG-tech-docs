import chromadb

from app.config import CHROMA_PATH, COLLECTION_NAME


client = chromadb.PersistentClient(path=CHROMA_PATH)

collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
)

# Chroma rejects very large single writes; stay well under its limit.
BATCH_SIZE = 1000


def reset_collection() -> None:
    """Drop and recreate the collection so a re-index leaves no stale chunks
    behind (e.g. from deleted documents or a previous chunking strategy)."""
    global collection
    client.delete_collection(COLLECTION_NAME)
    collection = client.get_or_create_collection(name=COLLECTION_NAME)


def add_chunks(chunks: list[dict], embeddings: list[list[float]]) -> None:
    ids = []
    per_source: dict[str, int] = {}
    for chunk in chunks:
        source = chunk["metadata"]["source"]
        n = per_source.get(source, 0)
        per_source[source] = n + 1
        ids.append(f"{source}::{n}")

    for start in range(0, len(chunks), BATCH_SIZE):
        end = start + BATCH_SIZE
        collection.upsert(
            ids=ids[start:end],
            documents=[chunk["content"] for chunk in chunks[start:end]],
            embeddings=embeddings[start:end],
            metadatas=[chunk["metadata"] for chunk in chunks[start:end]],
        )


def search(query_embedding: list[float], n_results: int = 5,) -> dict:
    return collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
    )
