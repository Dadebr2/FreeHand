"""Private lexical ranking and optional, dependency-free word embeddings."""
from __future__ import annotations

import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

_MAX_BYTES = 32 * 1024 * 1024


def normalize(text: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(ch))


def words(text: str) -> set[str]:
    return set(re.findall(r"[^\W_]+", normalize(text)))


def _unit(vector) -> tuple[float, ...]:
    if not all(math.isfinite(x) and abs(x) <= 1e10 for x in vector):
        raise ValueError("Invalid embedding vector")
    norm = math.hypot(*vector)
    return tuple(x / norm for x in vector) if norm else ()


@lru_cache(maxsize=2)
def _load(path: Path, signature: tuple) -> dict:
    try:
        with path.open(encoding="utf-8") as stream:
            header = stream.readline(256).split()
            count, dimensions = map(int, header)
            if not 1 <= count <= 50000 or not 2 <= dimensions <= 384 or count * dimensions > 1_500_000:
                return {}
            vectors = {}
            for _ in range(count):
                row = stream.readline(12000).split()
                if len(row) != dimensions + 1:
                    return {}
                vector = _unit(tuple(map(float, row[1:])))
                if vector:
                    vectors[normalize(row[0])] = vector
            return vectors
    except (OSError, ValueError, OverflowError):
        return {}


def embedding_status(path: Path) -> bool:
    try:
        return path.is_file() and 0 < path.stat().st_size <= _MAX_BYTES
    except OSError:
        return False


def _vectors(path: Path) -> dict:
    try:
        if path.is_file():
            stat = path.stat()
            if 0 < stat.st_size <= _MAX_BYTES:
                return _load(path, (stat.st_mtime_ns, stat.st_size, stat.st_ino))
    except OSError:
        pass
    return {}


def _centroid(tokens: set[str], vectors: dict) -> tuple[float, ...]:
    found = [vectors[word] for word in sorted(tokens) if word in vectors]
    return _unit(tuple(map(sum, zip(*found)))) if found else ()


def rank(rows: list, request: str, path: Path | None) -> list:
    query = words(request)
    vectors = _vectors(path) if path and query else {}
    query_vector = _centroid(query, vectors)

    def score(row):
        tokens = words(row[2])
        overlap = len(query & tokens)
        if not query_vector:
            return overlap
        similarity = sum(a * b for a, b in zip(query_vector, _centroid(tokens, vectors)))
        return overlap + max(0, similarity - 0.25)

    return sorted(rows, key=score, reverse=True)
