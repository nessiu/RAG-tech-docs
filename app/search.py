from app.embeddings import embed_texts
from app.vector_store import search


def main():
    question = input("Search query: ").strip()

    if not question:
        return

    query_embedding = embed_texts([question])[0]

    results = search(query_embedding, n_results=3)

    for i, document in enumerate(results["documents"][0]):
        metadata = results["metadatas"][0][i]

        print(f"\n--- RESULT {i + 1} ---")
        print(f"Source: {metadata['source']}")
        print(f"Section: {metadata['section']}")
        print(document[:500])


if __name__ == "__main__":
    main()