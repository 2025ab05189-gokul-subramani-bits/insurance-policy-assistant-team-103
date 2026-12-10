"""Document ingestion: parse -> chunk -> embed -> index   (Lesson L6)

Chunking strategy: one chunk per numbered clause ("### 2.6 Maternity Benefit").
Insurance wording is already organised into self-contained clauses, so a
structure-aware chunker keeps each coverage/exclusion rule intact and gives us
a precise citation anchor (policy + clause number) for grounded answers (L7-L8).

Run:  python -m insurebot.ingest      (rebuilds the Chroma index)
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .config import SETTINGS

FRONT_MATTER = re.compile(r"^---\n(.*?)\n---\n", re.S)
SECTION = re.compile(r"^## (\d+)\.\s+(.+)$")
CLAUSE = re.compile(r"^### (\d+\.\d+)\s+(.+)$")


@dataclass
class Chunk:
    chunk_id: str        # e.g. HEALTH-2.6
    policy_id: str       # HEALTH / MOTOR / TRAVEL
    policy_name: str
    section: str         # e.g. "Coverage"
    clause_id: str       # e.g. "2.6"
    clause_title: str    # e.g. "Maternity Benefit"
    text: str            # clause body
    source_file: str

    @property
    def citation(self) -> str:
        return f"[{self.policy_id} §{self.clause_id}]"

    def embedding_text(self) -> str:
        # Title + section are prepended so that the vector captures what the
        # clause is about, not only its body (improves recall for short queries).
        return f"{self.policy_name}. {self.section}: {self.clause_title}. {self.text}"


def parse_front_matter(raw: str) -> tuple[dict, str]:
    m = FRONT_MATTER.match(raw)
    if not m:
        raise ValueError("policy file is missing YAML-style front matter")
    meta = {}
    for line in m.group(1).splitlines():
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    return meta, raw[m.end():]


def chunk_policy(path: Path) -> list[Chunk]:
    meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
    chunks: list[Chunk] = []
    section, clause_id, title, lines = "", None, "", []

    def flush():
        if clause_id and lines:
            chunks.append(Chunk(
                chunk_id=f"{meta['policy_id']}-{clause_id}",
                policy_id=meta["policy_id"],
                policy_name=meta["policy_name"],
                section=section,
                clause_id=clause_id,
                clause_title=title,
                text=" ".join(l.strip() for l in lines if l.strip()),
                source_file=path.name,
            ))

    for line in body.splitlines():
        if (m := SECTION.match(line)):
            flush(); clause_id, lines = None, []
            section = m.group(2).strip()
        elif (m := CLAUSE.match(line)):
            flush(); lines = []
            clause_id, title = m.group(1), m.group(2).strip()
        elif clause_id:
            lines.append(line)
    flush()
    return chunks


def load_all_chunks(policy_dir: Path | None = None) -> list[Chunk]:
    policy_dir = policy_dir or SETTINGS.policy_dir
    chunks: list[Chunk] = []
    for path in sorted(policy_dir.glob("*.md")):
        chunks.extend(chunk_policy(path))
    if not chunks:
        raise RuntimeError(f"no policy clauses found in {policy_dir}")
    return chunks


# --------------------------------------------------------------------------
# Embeddings + vector store
# --------------------------------------------------------------------------
_EMBEDDER = None


def get_embedder():
    """Lazy-load the sentence-transformers model once per process."""
    global _EMBEDDER
    if _EMBEDDER is None:
        from sentence_transformers import SentenceTransformer
        _EMBEDDER = SentenceTransformer(SETTINGS.embed_model)
    return _EMBEDDER


def embed(texts: list[str]) -> list[list[float]]:
    # normalize_embeddings=True -> dot product == cosine similarity
    return get_embedder().encode(texts, normalize_embeddings=True).tolist()


def get_collection(reset: bool = False):
    import chromadb
    client = chromadb.PersistentClient(path=str(SETTINGS.chroma_dir))
    if reset:
        try:
            client.delete_collection(SETTINGS.collection)
        except Exception:
            pass
    return client.get_or_create_collection(
        SETTINGS.collection, metadata={"hnsw:space": "cosine"}
    )


def build_index() -> int:
    chunks = load_all_chunks()
    col = get_collection(reset=True)
    col.add(
        ids=[c.chunk_id for c in chunks],
        documents=[c.text for c in chunks],
        embeddings=embed([c.embedding_text() for c in chunks]),
        metadatas=[{
            "policy_id": c.policy_id, "policy_name": c.policy_name,
            "section": c.section, "clause_id": c.clause_id,
            "clause_title": c.clause_title, "source_file": c.source_file,
        } for c in chunks],
    )
    return len(chunks)


if __name__ == "__main__":
    n = build_index()
    print(f"Indexed {n} clauses into '{SETTINGS.collection}' at {SETTINGS.chroma_dir}")
