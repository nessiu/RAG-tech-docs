import re

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$")

MIN_CHARS = 200
# all-MiniLM-L6-v2 only reads the first 256 tokens; ~800 chars keeps nearly
# every chunk inside that window so none of its text is ignored at search time.
MAX_CHARS = 800
OVERLAP = 150


FENCE_RE = re.compile(r"^\s*(```|~~~)")


def _sections(document: dict):
    """Yield (section_title, text) pairs, splitting on Markdown headings.

    The heading line is kept in the text so each chunk carries its own context.
    Lines inside fenced code blocks are never treated as headings (shell and
    Dockerfile comments start with ``#`` too). Blank lines are kept (collapsed
    to one) so paragraph boundaries survive for ``_split_long``.
    """
    current_title = "Introduction"
    current_lines: list[str] = []
    in_fence = False

    for line in document["content"].splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence

        match = None if in_fence else HEADING_RE.match(line)
        if match:
            text = "\n".join(current_lines).strip()
            if text:
                yield current_title, text
            current_title = match.group(2).strip()
            current_lines = [line]
        elif line.strip() or (current_lines and current_lines[-1].strip()):
            current_lines.append(line.rstrip() if not in_fence else line)

    text = "\n".join(current_lines).strip()
    if text:
        yield current_title, text


def _hard_split(text: str, max_chars: int, overlap: int) -> list[str]:
    """Split text with no paragraph breaks into pieces <= max_chars, cutting at
    whitespace where possible and overlapping consecutive pieces."""
    pieces: list[str] = []
    while len(text) > max_chars:
        cut = max(text.rfind("\n", 0, max_chars), text.rfind(" ", 0, max_chars))
        if cut <= overlap:
            cut = max_chars
        pieces.append(text[:cut].rstrip())
        start = cut - overlap
        space = text.find(" ", start, cut)
        if space != -1:
            start = space + 1
        text = text[start:]
    pieces.append(text)
    return pieces


def _split_long(text: str, max_chars: int, overlap: int) -> list[str]:
    """Split a long string into pieces <= max_chars, preserving paragraph
    boundaries where possible and overlapping hard splits by `overlap` chars."""
    if len(text) <= max_chars:
        return [text]

    pieces: list[str] = []
    buf = ""

    for para in text.split("\n\n"):
        candidate = f"{buf}\n\n{para}" if buf else para

        if len(candidate) <= max_chars:
            buf = candidate
            continue

        # candidate is too big. If buf is small (e.g. just a heading), keep it
        # attached to para instead of emitting a tiny standalone chunk.
        if buf and len(buf) < overlap:
            para = candidate
        elif buf:
            pieces.append(buf)

        if len(para) <= max_chars:
            buf = para
        else:
            *full, buf = _hard_split(para, max_chars, overlap)
            pieces.extend(full)

    if buf:
        # Fold a tiny trailing piece into the previous one (slightly exceeding
        # max_chars) rather than emitting a near-empty chunk.
        if pieces and len(buf) < overlap:
            pieces[-1] = f"{pieces[-1]}\n\n{buf}"
        else:
            pieces.append(buf)

    return pieces


def chunk_document(
    document: dict,
    min_chars: int = MIN_CHARS,
    max_chars: int = MAX_CHARS,
    overlap: int = OVERLAP,
) -> list[dict]:
    sections = list(_sections(document))

    merged: list[tuple[str, str]] = []
    buf_title: str | None = None
    buf_text = ""

    for title, text in sections:
        if buf_title is None:
            buf_title, buf_text = title, text
        else:
            buf_text = f"{buf_text}\n\n{text}"

        if len(buf_text) >= min_chars:
            merged.append((buf_title, buf_text))
            buf_title, buf_text = None, ""

    if buf_title is not None and buf_text:
        if merged:
            last_title, last_text = merged[-1]
            merged[-1] = (last_title, f"{last_text}\n\n{buf_text}")
        else:
            merged.append((buf_title, buf_text))

    chunks: list[dict] = []
    for title, text in merged:
        for piece in _split_long(text, max_chars, overlap):
            if not piece.strip():
                continue
            chunks.append(
                {
                    "content": piece,
                    "metadata": {
                        "source": document["metadata"]["source"],
                        "section": title,
                    },
                }
            )

    return chunks


if __name__ == "__main__":
    from ingestion.loader import load_documents

    docs = load_documents("documents")
    total = 0
    for doc in docs:
        chunks = chunk_document(doc)
        total += len(chunks)
        sizes = [len(c["content"]) for c in chunks]
        avg = sum(sizes) // len(sizes) if sizes else 0
        print(
            f"{doc['metadata']['source']}: {len(chunks)} chunks, "
            f"avg {avg} chars, min {min(sizes) if sizes else 0}, max {max(sizes) if sizes else 0}"
        )
    print(f"\nTotal: {total} chunks")
