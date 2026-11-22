# retrieval/ — Member 2: find the most similar counselor answer

| File | What to write |
|---|---|
| `notebooks/01_build_corpus.ipynb` | merge MentalChat16K + Amod into `corpus.csv` (id, question, answer, topic, source) |
| `notebooks/02_build_index_and_eval.ipynb` | Whoosh index + TF-IDF cosine ranking, top-k accuracy |
| `notebooks/03_embedding_rerank_gpu.ipynb` | optional, **Kaggle GPU**: MiniLM re-ranking, compare |
| `src/build_corpus.py` | corpus building code |
| `src/index.py` | build/open the Whoosh index in `retrieval/index/` |
| `src/retrieve.py` | `retrieve(text, need)` used by the app |
| `src/adapt_reply.py` | shorten a long counselor answer to 2–4 friendly sentences |

**Deliverable:** `retrieve()` working + index files.
