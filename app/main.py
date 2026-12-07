from app.config import ASSISTANT_NAME
from app.embeddings import embed_texts
from app.vector_store import search
from app.generator import generate_answer
import re

# A citation like [1], [1, 3], [2; 4] or 【1†L3-L5】 (gpt-oss style). The
# lookbehind skips indexing in code such as arr[3] or items[0]; 【 never
# appears in code, and gpt-oss writes it directly after a word.
CITATION_RE = re.compile(
    r"(?:(?<!\w)\[|【)(\d+(?:\s*[,;]\s*\d+)*)[^\[\]【】\n]*[\]】]"
)


def _citation_indices(match: re.Match) -> list[int]:
    """Zero-based chunk indices referenced by one citation match."""
    return [int(n) - 1 for n in re.findall(r"\d+", match.group(1))]


def ask(question: str, n_results: int = 3) -> str:
    query_embedding = embed_texts([question])[0]

    results = search(query_embedding, n_results=n_results)

    chunks = [
        {
            "content": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
        }
        for i in range(len(results["documents"][0]))
    ]

    if not chunks:
        return "I couldn't find any relevant documentation for that question."

    answer = generate_answer(question, chunks)

    matches = list(CITATION_RE.finditer(answer))
    cited_indices = sorted(
        {i for m in matches for i in _citation_indices(m) if 0 <= i < len(chunks)}
    )

    if not cited_indices:
        return answer

    old_to_new = {old: new for new, old in enumerate(cited_indices)}

    def renumber(match):
        new = sorted(
            {old_to_new[i] + 1 for i in _citation_indices(match) if i in old_to_new}
        )
        if not new:
            return match.group(0)
        return "[" + ", ".join(str(n) for n in new) + "]"

    answer = CITATION_RE.sub(renumber, answer)

    sources = "\n".join(
        f"  [{new + 1}] {chunks[old]['metadata']['source']} "
        f"— {chunks[old]['metadata']['section']}"
        for new, old in enumerate(cited_indices)
    )

    return f"{answer}\n\nSources:\n{sources}"


def main():
    print(f"{ASSISTANT_NAME}")
    print("Type your question, or 'quit' to exit.\n")

    while True:
        question = input("question> ").strip()

        if question.lower() in {"quit", "exit", "q"}:
            break
        if not question:
            continue

        print()
        print(ask(question))
        print()


if __name__ == "__main__":
    main()