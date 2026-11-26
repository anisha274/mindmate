# retrieval/ — Member 2: find the best counselor answer

`retrieve(text, need)` finds the most similar counselor answer in a corpus and turns it into a short,
warm, safe chat reply (2–3 sentences). It supplies the `"reply"` field of the `/chat` response.

## Corpus: team decision

**Team decision: Amod replaced by CounselChat (nbertagnolli/counsel-chat).**
Reason: `Amod/mental_health_counseling_conversations` is a gated dataset on the Hugging Face Hub
(manual approval, up to 10 days). CounselChat is ungated, MIT licensed, and is one of Amod's two original
sources. **Do not combine the two later**: Amod contains CounselChat's rows, so the corpus would get duplicates.

| Source | Hub id | question | answer | ids |
|---|---|---|---|---|
| MentalChat16K | `ShenLab/MentalChat16K` | `input` | `output` | `mc_000123` |
| CounselChat | `nbertagnolli/counsel-chat` | `questionTitle` + `questionText` | `answerText` | `cc_000045` |

Cleaning (`src/build_corpus.py`): case-preserving whitespace clean (Member 1's `clean_text` lower-cases, which
would make every reply lower-case), drop empty rows, drop duplicate (question, answer) pairs, drop answers
under 20 words, keep the 3 most-upvoted answers per CounselChat `questionID`, and cut answers longer than
150 words at a sentence boundary (size limit, see below). Result: **17,622 rows**
(15,978 MentalChat16K + 1,644 CounselChat). Columns: `id, question, answer, source`.

## How it fits the `/chat` pipeline

```
/chat -> safety.check_crisis (Member 3, always first)
      -> predict_need (Member 1)          need = vent | advice | task | unclear
      -> retrieve(text, need)  <- this module (app/pipeline.py only reaches it with "vent" or "advice")
```

`retrieve()` = Whoosh search (top 20) -> TF-IDF cosine between the user text and each candidate's question
-> keep the top 3 -> use the first whose adapted reply is non-empty (passes the safety filter).
If the best cosine is below `THRESHOLD` (0.1), nothing is found, or no top-3 answer is safe, it returns a gentle
listening reply with `score` 0.0 and `source_id` `"fallback"`. The fallback text is a copy of `LISTENING_FALLBACK`
in `app/pipeline.py` (copied, not imported, to avoid a circular import).

`need` handling: anything other than vent/advice/task/unclear is treated as `"advice"`. `"vent"` puts sentences
that validate the feeling ("it sounds", "understandable", "makes sense", ...) first; everything else uses the normal
`adapt_reply()`. The return shape never changes.

**Nothing is built at app startup.** The Whoosh index and the fitted TF-IDF are built offline and committed to git;
the app only loads them (lazily, on the first `retrieve()` call, about 3 s once; later calls take roughly 30–200 ms).
If a file is missing or unreadable, `retrieve()` logs a warning and returns the fallback reply instead of crashing.
`retrieval/index/` (older design) is no longer used.

## Rebuild (only when the corpus changes)

```powershell
python -m retrieval.src.build_corpus     # downloads both datasets, writes retrieval/corpus.csv
python -m retrieval.src.index            # builds models/retrieval_index/ AND models/tfidf_retrieval.pkl
git add retrieval/corpus.csv models/retrieval_index models/tfidf_retrieval.pkl   # commit them together
```

The three outputs belong together: the index only stores ids, and `search()` reads question and answer text from
`retrieval/corpus.csv` by id, so a new corpus with an old index would return wrong rows. Rebuilding produces new
binary index files each time, so rebuild and commit only when `corpus.csv` really changed.
Notebooks `01_build_corpus.ipynb` and `02_build_index_and_eval.ipynb` do the same steps and show the numbers.

## Function contract (other members call these)

| Function | Returns |
|---|---|
| `retrieve(text: str, need: str = "advice") -> Dict` | `{"reply": str, "score": float, "source_id": str}` (never raises) |
| `build_index(corpus_csv: str) -> None` | rebuilds `models/retrieval_index/` (offline) |
| `search(query: str, k: int = 20)` | list of `{"id", "question", "answer"}`; `[]` for empty/odd input or a missing index |
| `adapt_reply(answer: str, max_sentences: int = 3) -> str` | short reply, or `""` if fewer than 2 safe sentences remain |
| `build_corpus() -> pd.DataFrame` | columns exactly `id, question, answer, source` |

`index.py` exposes `INDEX_DIR` (`models/retrieval_index`). Extra offline helpers: `build_tfidf()` (retrieve.py),
`build_corpus_with_stats()` and `save_corpus()` (build_corpus.py).

## Safety filter (`src/adapt_reply.py`)

Replies come only from counselor answers in the corpus, or the one generic listening line. `adapt_reply()`:

1. Replaces links, e-mails, phone numbers, "Dr. X" names and `[Name]` placeholders with a marker, and **drops every
   sentence that contained one**, so no headless fragments are left.
2. Cuts greetings ("Hi Sarah,") and signatures ("Best wishes, Jane Doe, LMFT", "- Name, LPC", "Warmly, ...").
3. Splits sentences with a regex that does not break on "Dr." / "e.g." / "i.e.".
4. Drops any sentence matching `UNSAFE_PATTERNS`: medication (medication, meds, pill, SSRI, prescri*, dosage, mg,
   psychiatrist, ...), diagnosis (diagnos*, disorder, symptoms, "you have/may have <condition>", PTSD/ADHD/OCD/bipolar),
   suicide/self-harm and hotline talk, US-specific items (911, 988, 1-800, "in your state", insurance), leftover links.
5. Drops therapist self-promotion matching `PROMO_PATTERNS` (contact me, my practice/website, free consultation, "clients", ...).
6. Keeps the first 3 remaining sentences; returns `""` if fewer than 2 are left, so `retrieve()` tries the next candidate.

Both pattern lists are module-level in `adapt_reply.py` for the team to review. `safety/` has no reply filter of its
own (it only checks the user's incoming message), so nothing is shared with it. Check over the whole corpus:
adapting all 17,622 answers gives 17,325 non-empty replies (1.7% empty; 0.2% for MentalChat16K, 16% for CounselChat),
about 3 sentences each, and a scan of those replies found no links, e-mails, brackets, phone numbers, hotline,
medication or diagnosis words, credentials or "Dr".

## Top-k results (notebook 02)

200 corpus rows sampled with `random_state=42`. Each query = first ~60% of a corpus question, stopwords dropped, a
few words swapped with a small synonym dictionary. A hit = same `id` or same normalised question text.

| Method | top-1 | top-5 | avg ms/query |
|---|---|---|---|
| (a) Whoosh ranking alone | 0.985 | 1.000 | 521 |
| (b) Whoosh + TF-IDF cosine re-rank (**used by the app**) | 0.990 | 1.000 | 524 |

Fallback rate on these queries: 0.5% (1/200). The safety filter skipped the #1 candidate for 2.0% (4/200).

How to read this: the queries are shortened copies of questions that are in the index, so this measures recall of
near-duplicates, and both methods score very high. It does not show how well real, differently-worded student
messages are matched. Re-ranking helps only a little here; the latency is for these long queries (real chat
messages are shorter, see above). Notebook 03 (optional, GPU, run on Kaggle) re-ranks the same top 20 with
`all-MiniLM-L6-v2` and adds a row to this table.

## Sizes (limit: all three together < 50 MB)

| File | Size |
|---|---|
| `retrieval/corpus.csv` | 25.5 MB |
| `models/retrieval_index/` | 6.9 MB |
| `models/tfidf_retrieval.pkl` | 2.6 MB |
| **Total** | **35.0 MB** |

To stay under the limit: answers are cut to ~150 words, the index stores only ids (question text is searchable
but not stored, no word positions), and the TF-IDF uses `min_df=2`.

## Versions used to build the index

- Python 3.11.9
- whoosh-reloaded 2.7.5
- scikit-learn 1.6.1 (pinned in requirements.txt; the pickle must be loaded with the same version)
- pandas 3.1.1, numpy 2.4.6, joblib 1.6.0, datasets 5.2.0

## Files

| File | What it does |
|---|---|
| `src/build_corpus.py` | `build_corpus()`: load, clean, merge, save `corpus.csv` |
| `src/index.py` | `build_index()` (offline) and `search()`; `python -m retrieval.src.index` builds index + TF-IDF |
| `src/retrieve.py` | `retrieve()`, TF-IDF fit helper (offline) and loader |
| `src/adapt_reply.py` | `adapt_reply()` and the safety pattern lists |
| `notebooks/01_build_corpus.ipynb` | builds the corpus, cleaning table, length stats |
| `notebooks/02_build_index_and_eval.ipynb` | builds index + TF-IDF, demo, raw-vs-adapted examples, evaluation |
| `notebooks/03_embedding_rerank_gpu.ipynb` | optional MiniLM re-rank (Kaggle GPU; written, not run here) |
