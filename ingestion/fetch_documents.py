import argparse
import time
from collections import deque
from urllib.parse import urlparse, urljoin, urldefrag

import requests
from bs4 import BeautifulSoup
from markdownify import markdownify as md

from app.config import DOCUMENTS_DIR


def slugify(path: str) -> str:
    parts = [p for p in path.strip("/").split("/") if p]
    if not parts:
        return "index"
    return "-".join(parts)


def extract_main(soup: BeautifulSoup) -> BeautifulSoup:
    for tag in soup(["script", "style", "nav", "header", "footer", "aside"]):
        tag.decompose()
    main = soup.find("main") or soup.find("article") or soup.body or soup
    return main


def same_host(base: str, url: str) -> bool:
    return urlparse(base).netloc == urlparse(url).netloc


def crawl(start_url: str, max_pages: int, path_prefix: str, delay: float, overwrite: bool):
    import os

    os.makedirs(DOCUMENTS_DIR, exist_ok=True)

    session = requests.Session()
    session.headers["User-Agent"] = "RAG-tech-docs-bot/1.0"

    seen = set()
    queue = deque([urldefrag(start_url)[0]])
    saved = 0
    errors = 0

    while queue and saved < max_pages:
        url = queue.popleft()
        if url in seen:
            continue
        seen.add(url)

        parsed = urlparse(url)
        if path_prefix and not parsed.path.startswith(path_prefix):
            continue

        filename = f"{slugify(parsed.path)}.md"
        filepath = os.path.join(DOCUMENTS_DIR, filename)
        already_saved = os.path.exists(filepath) and not overwrite

        # Pages already on disk are still fetched so their links get followed;
        # otherwise re-running a crawl would stop at the (saved) start page.
        try:
            response = session.get(url, timeout=30)
            response.raise_for_status()
        except Exception as e:
            print(f"[err]  {url}: {e}")
            errors += 1
            time.sleep(delay)
            continue

        soup = BeautifulSoup(response.text, "html.parser")
        links = [a["href"] for a in soup.find_all("a", href=True)]

        if already_saved:
            print(f"[skip] {url} (already saved)")
        else:
            title = soup.title.string.strip() if soup.title and soup.title.string else ""
            main = extract_main(soup)
            markdown = md(str(main), heading_style="ATX").strip()
            # Most pages already start with their own H1; only add the <title>
            # when they don't, to avoid a duplicated heading.
            if title and not markdown.startswith("# "):
                markdown = f"# {title}\n\n{markdown}"
            if len(markdown) < 50:
                print(f"[skip] {url} (too little content)")
            else:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(markdown + "\n")
                print(f"[ok]   {url} -> {filename}")
                saved += 1

        for href in links:
            next_url = urldefrag(urljoin(url, href))[0]
            if same_host(start_url, next_url) and next_url not in seen:
                queue.append(next_url)

        time.sleep(delay)

    print(f"\nDone. Saved {saved} pages ({errors} errors).")
    return saved


def main():
    parser = argparse.ArgumentParser(
        description="Fetch a docs site as Markdown into the corpus and re-index."
    )
    parser.add_argument("--url", required=True, help="Start URL to crawl.")
    parser.add_argument("--max-pages", type=int, default=50, help="Max pages to save.")
    parser.add_argument(
        "--path-prefix",
        default="",
        help="Only follow URLs whose path starts with this prefix (e.g. /docs/).",
    )
    parser.add_argument("--delay", type=float, default=0.5, help="Seconds between requests.")
    parser.add_argument("--overwrite", action="store_true", help="Re-fetch even if file exists.")
    parser.add_argument("--no-index", action="store_true", help="Don't re-index after fetching.")
    args = parser.parse_args()

    saved = crawl(
        args.url,
        max_pages=args.max_pages,
        path_prefix=args.path_prefix,
        delay=args.delay,
        overwrite=args.overwrite,
    )

    if saved and not args.no_index:
        print("\nRe-indexing...")
        from ingestion.index_documents import main as index_main

        index_main()


if __name__ == "__main__":
    main()
