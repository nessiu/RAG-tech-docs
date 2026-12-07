# RAG Tech Docs Assistant

Ask questions about a set of Markdown docs in your terminal. You get a short answer with numbered citations and a list of the files and sections each one comes from.

It ships with a few pages of the Docker documentation, but it works on any folder of `.md` files.

```
question> How do I run a multi-container app without typing long docker run commands?

Define all your services in one Compose file and start them with
`docker compose up` [1][2]. If you change something, run it again and
Compose reconciles the differences for you [3].

Sources:
  [1] what-is-docker-compose.md — What is Docker Compose?
  [2] what-is-docker-compose.md — Try it out
  [3] what-is-docker-compose.md — Explanation
```

## How it works

1. **Index (run once):** each Markdown file is split into chunks of about 800 characters, using headings and paragraphs as the break points. Each chunk is turned into an embedding (a list of numbers that captures its meaning) with `all-MiniLM-L6-v2` and stored in a local ChromaDB database (`.chroma/`).
2. **Retrieve:** your question is embedded the same way, and the 3 most similar chunks are looked up.
3. **Answer:** those chunks and your question are sent to an LLM through Ollama. It is told to answer only from the chunks and to cite them. The citations are renumbered and printed with their sources.

## Setup

Requires Python 3.10+ and Ollama, either installed locally or used through an ollama.com API key.

**1. Install**

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**2. Choose an LLM**

- **Local:** install [Ollama](https://ollama.com), then run `ollama pull llama3.2`. Nothing else to configure.
- **Cloud:** create a `.env` file in the project root containing `OLLAMA_API_KEY=your_key`. You can get a key at [ollama.com/settings/keys](https://ollama.com/settings/keys).

**3. Index the documents**

```bash
python -m ingestion.index_documents
```

Run this again whenever the documents change. Each run rebuilds the collection from scratch.

**4. Ask questions**

```bash
python -m app.main
```

Type `quit` to exit.

## Using your own docs

Point the app at another folder of Markdown files. Use the same settings when you index and when you ask questions:

```bash
export CORPUS_DIR=my-docs COLLECTION_NAME=my_docs CORPUS_TOPIC="my topic"
python -m ingestion.index_documents
python -m app.main
```

Or download a docs site as Markdown. This crawls links on the same site, saves each page to the docs folder, then re-indexes:

```bash
python -m ingestion.fetch_documents --url https://docs.docker.com/get-started/ --max-pages 50
```

Flags: `--path-prefix /get-started/` (only follow URLs under that path), `--overwrite` (re-save pages that already exist), `--no-index` (save the pages without re-indexing).

To check what the search finds without calling the LLM, run `python -m app.search`.

## Configuration

Set these as environment variables or in `.env`.

| Variable | Default | Purpose |
|---|---|---|
| `CORPUS_DIR` | `documents/` | Folder of Markdown files |
| `COLLECTION_NAME` | `docker_docs` | Name of the ChromaDB collection (use one per set of docs) |
| `CORPUS_TOPIC` | `the provided documentation` | Topic named in the LLM prompt |
| `ASSISTANT_NAME` | `Docs Assistant` | Name shown when the chat starts |
| `CHROMA_PATH` | `.chroma/` | Where the vector database is stored |
| `OLLAMA_API_KEY` | – | Set it to use Ollama cloud |
| `OLLAMA_HOST` | `http://localhost:11434` (or `https://ollama.com` with a key) | Ollama server address |
| `OLLAMA_MODEL` | `llama3.2` (or `gpt-oss:120b-cloud` with a key) | Model used to answer |

## Project structure

```
app/
  main.py           # Chat loop: retrieve, answer, format citations
  search.py         # Search only, no LLM
  generator.py      # Prompt and Ollama API call
  embeddings.py     # Embedding model
  vector_store.py   # ChromaDB read/write
  config.py         # Settings from env / .env
ingestion/
  loader.py         # Reads .md files
  chunker.py        # Splits docs into chunks
  index_documents.py  # Load → chunk → embed → store
  fetch_documents.py  # Download a docs site as Markdown
documents/          # Default docs (Docker)
```
