from pathlib import Path

def load_documents(directory: str) -> list[dict]:
    """
    Load all Markdown files from a directory.

    Returns a list of directories containing the file content and basic metadata
    """

    documents = []

    for path in Path(directory).glob("*.md"):
        content = path.read_text(encoding="utf-8")

        documents.append(
            {
                "content": content,
                "metadata": {
                    "source": path.name,
                }
            }
        )
    return documents 

if __name__ == "__main__":
    documents = load_documents("documents")

    print(f"Loaded {len(documents)} documents")

    for document in documents:
        print(
            f"- {document['metadata']['source']}: "
            f"{len(document['content'])} characters"
        )