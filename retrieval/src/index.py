"""
Owner: Member 2. Whoosh index helpers.

The index is built OFFLINE (python -m retrieval.src.index) and committed to git in
models/retrieval_index/. The app only opens it; nothing is built at runtime.

Size rule: corpus.csv + index + pickle must stay < 50 MB, so the index only makes the
question text searchable (stemmed, no word positions, nothing stored but the id).
Question and answer text are looked up by id from corpus.csv (loaded once and cached)
inside search(). search() still returns {id, question, answer}.
"""
import logging
import re
import shutil
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
from whoosh import index as whoosh_index
from whoosh.analysis import StemmingAnalyzer
from whoosh.fields import ID, TEXT, Schema
from whoosh.qparser import OrGroup, QueryParser

log = logging.getLogger("mindmate.retrieval")

ROOT = Path(__file__).resolve().parents[2]
INDEX_DIR = ROOT / "models" / "retrieval_index"
CORPUS_CSV = ROOT / "retrieval" / "corpus.csv"
MAX_QUERY_TERMS = 100            # very long messages: only the first terms are searched

_lock = threading.Lock()
_ix = None                       # cached whoosh index
_searcher = None                 # cached searcher (reused across calls)
_rows: Optional[Dict[str, Tuple[str, str]]] = None   # id -> (question, answer), loaded once


def _schema() -> Schema:
    return Schema(id=ID(stored=True, unique=True),
                  question=TEXT(stored=False, phrase=False, analyzer=StemmingAnalyzer()))


def _reset_cache() -> None:
    """Close and forget the cached index/searcher/answers (needed before rebuilding)."""
    global _ix, _searcher, _rows
    with _lock:
        if _searcher is not None:
            try:
                _searcher.close()
            except Exception:
                pass
        if _ix is not None:
            try:
                _ix.close()
            except Exception:
                pass
        _ix = _searcher = _rows = None


def _folder_size(path: Path) -> int:
    return sum(f.stat().st_size for f in Path(path).rglob("*") if f.is_file())


def build_index(corpus_csv: str) -> None:
    """Delete and recreate INDEX_DIR, index every corpus row, merge to ONE segment.

    Offline only. Fields: id (unique, stored) and question (stemmed, searchable only).
    Answers are not indexed (see module docstring); question/answer text is read from
    retrieval/corpus.csv by search(), so build from that same file.
    """
    start = time.time()
    _reset_cache()
    df = pd.read_csv(corpus_csv, dtype=str, keep_default_na=False)
    if Path(corpus_csv).resolve() != CORPUS_CSV.resolve():
        log.warning("Index built from %s but search() reads answers from %s", corpus_csv, CORPUS_CSV)

    if INDEX_DIR.exists():
        shutil.rmtree(INDEX_DIR)                 # no stale segments
    INDEX_DIR.mkdir(parents=True)
    ix = whoosh_index.create_in(str(INDEX_DIR), _schema())
    writer = ix.writer(limitmb=256)
    for row_id, question in zip(df["id"], df["question"]):
        writer.add_document(id=row_id, question=question)
    writer.commit()
    ix.optimize()                                # single segment
    ix.close()
    (INDEX_DIR / "MAIN_WRITELOCK").unlink(missing_ok=True)   # Whoosh leaves this empty lock file behind
    print(f"Indexed {len(df)} rows in {time.time() - start:.1f}s; "
          f"index folder size: {_folder_size(INDEX_DIR) / 1e6:.2f} MB")


def _load_rows() -> Dict[str, Tuple[str, str]]:
    """Load retrieval/corpus.csv once and cache an id -> (question, answer) dict."""
    global _rows
    if _rows is None:
        df = pd.read_csv(CORPUS_CSV, dtype=str, keep_default_na=False, usecols=["id", "question", "answer"])
        _rows = {i: (q, a) for i, q, a in zip(df["id"], df["question"], df["answer"])}
    return _rows


def _open() -> bool:
    """Open the index once and cache it. Returns False if it is missing or unreadable."""
    global _ix, _searcher
    if _searcher is not None:
        return True
    try:
        if not INDEX_DIR.exists() or not whoosh_index.exists_in(str(INDEX_DIR)):
            log.warning("Retrieval index not found at %s; run `python -m retrieval.src.index`.", INDEX_DIR)
            return False
        _ix = whoosh_index.open_dir(str(INDEX_DIR))
        _searcher = _ix.searcher()
        return True
    except Exception:
        log.exception("Could not open the retrieval index at %s", INDEX_DIR)
        _ix = _searcher = None
        return False


def _clean_query(query: str) -> str:
    """Keep only lower-case word characters so nothing can break the query parser.

    Lower-casing also turns the parser keywords AND/OR/NOT into plain words.
    """
    terms = re.sub(r"[\W_]+", " ", str(query).lower()).split()
    return " ".join(terms[:MAX_QUERY_TERMS])


def search(query: str, k: int = 20) -> List[Dict[str, str]]:
    """Return up to k candidates [{"id", "question", "answer"}], best Whoosh score first.

    Never raises: an empty/odd query, a missing index or a missing corpus gives [].
    """
    try:
        cleaned = _clean_query(query)
        if not cleaned or k < 1:
            return []
        with _lock:
            if not _open():
                return []
            parser = QueryParser("question", _ix.schema, group=OrGroup.factory(0.9))
            hits = _searcher.search(parser.parse(cleaned), limit=int(k))
            found = [h["id"] for h in hits]
        if not found:
            return []
        rows = _load_rows()
        return [{"id": i, "question": rows[i][0], "answer": rows[i][1]} for i in found if i in rows]
    except Exception:
        log.exception("search() failed")
        return []


if __name__ == "__main__":
    # one go: Whoosh index + TF-IDF pickle, both from retrieval/corpus.csv
    from retrieval.src.retrieve import build_tfidf
    build_index(str(CORPUS_CSV))
    build_tfidf(str(CORPUS_CSV))
