from ingestion.loader import load_documents
from ingestion.chunker import chunk_document
from app.embeddings import embed_texts
from app.vector_store import add_chunks, reset_collection
from app.config import DOCUMENTS_DIR


def main():
    documents = load_documents(DOCUMENTS_DIR)

    all_chunks = []

    for document in documents:
        chunks = chunk_document(document)
        all_chunks.extend(chunks)

    print(f"Loaded {len(documents)} documents")
    print(f"Created {len(all_chunks)} chunks")

    embeddings = embed_texts(
        [chunk["content"] for chunk in all_chunks]
    )

    reset_collection()
    add_chunks(all_chunks, embeddings)

    print("Documents indexed successfully.")


if __name__ == "__main__":
    main()