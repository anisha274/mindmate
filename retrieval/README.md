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

`retrieve()` = Whoosh search (top 20) -> TF-IDF re-rank -> keep the top 3 -> use the first whose adapted reply is
non-empty (passes the safety filter). The re-rank score is

```
final_score = W_QUESTION * cos(user text, question) + W_ANSWER * cos(user text, answer)     # 0.7 and 0.3
```

(module constants in `retrieve.py`; one TF-IDF vectorizer fitted offline on all questions **and** answers).

**`THRESHOLD` (0.09) is only a "nothing matched" guard, not a quality filter.** If the best `final_score` is below it,
nothing is found, or no top-3 answer is safe, `retrieve()` returns a gentle listening reply with `score` 0.0 and
`source_id` `"fallback"`. The score cannot separate good from bad replies (see the spot check below: a good match
scored 0.10, an off-topic one 0.30), so raising the threshold would drop good replies and keep bad ones.
The fallback text is a copy of `LISTENING_FALLBACK` in `app/pipeline.py` (copied, not imported, to avoid a circular
import).

`need` handling: anything other than vent/advice/task/unclear is treated as `"advice"`. `"vent"` puts sentences
that validate the feeling ("it sounds", "understandable", "makes sense", ...) first; everything else uses the normal
`adapt_reply()`. The return shape never changes.

**Nothing is built at app startup.** The Whoosh index and the fitted TF-IDF are built offline and committed to git;
the app only loads them (lazily, on the first `retrieve()` call, about 3 s once; later calls take roughly 30–200 ms).
If a file is missing or unreadable, `retrieve()` logs a warning and returns the fallback reply instead of crashing.
`retrieval/index/` (older design) is no longer used. A build-time warm-up such as `retrieve("hello")` (as in the
m4-app Dockerfile) only loads the committed files; it builds nothing.

## Rebuild (only when the corpus changes)

```powershell
python -m retrieval.src.build_corpus     # downloads both datasets, writes retrieval/corpus.csv
python -m retrieval.src.index            # builds models/retrieval_index/ AND models/tfidf_retrieval.pkl
                                         # (TF-IDF fitted on questions + answers, exactly what retrieve() expects)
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
3. Splits sentences with a regex that does not break on "Dr." / "e.g." / "i.e." and does split glued sentences
   ("situation.Your friend" has no space in some CounselChat answers).
4. Drops any sentence matching `UNSAFE_PATTERNS`: medication (medication, meds, pill, SSRI, prescri*, dosage, mg,
   psychiatrist, ...), diagnosis (diagnos*, disorder, symptoms, "you have/may have <condition>", PTSD/ADHD/OCD/bipolar),
   suicide/self-harm and hotline talk, US-specific items (911, 988, 1-800, "in your state", insurance), leftover links.
5. Drops therapist self-promotion matching `PROMO_PATTERNS` (contact me, my practice/website, free consultation, "clients", ...).
6. Drops site chatter openers (`OPENER_PATTERNS`: "Thank you for your question", "Great question") and cuts the answer
   where a list starts (`LIST_PATTERNS`: "Here are some tips:", "1. ...", a sentence ending in a colon), so no dangling
   "...may help: 1." stub is left in the reply.
7. Keeps the first 3 remaining sentences; returns `""` if fewer than 2 are left, so `retrieve()` tries the next candidate.

The pattern lists (`UNSAFE_PATTERNS`, `PROMO_PATTERNS`, `OPENER_PATTERNS`, `LIST_PATTERNS`) are module-level in
`adapt_reply.py` for the team to review. `safety/` has no reply filter of its own (it only checks the user's incoming
message), so nothing is shared with it. Check over the whole corpus: adapting all 17,622 answers gives 16,528
non-empty replies (6.2% empty: 6.4% for MentalChat16K, whose answers often start a numbered list early, and 4.0% for
CounselChat), about 3 sentences each. A scan of those replies found no links, e-mails, brackets, phone numbers,
hotline, medication or diagnosis words, credentials or "Dr", no list stubs, no glued sentences and no
"thank you for your question" openers. When a candidate gives no safe reply, `retrieve()` tries the next of the top 3.

## Top-k results (notebook 02)

200 corpus rows sampled with `random_state=42`. Each query = first ~60% of a corpus question, stopwords dropped, a
few words swapped with a small synonym dictionary. A hit = same `id` or same normalised question text.

| Method | top-1 | top-5 | avg ms/query |
|---|---|---|---|
| (a) Whoosh ranking alone | 0.985 | 1.000 | 678 |
| (b) Whoosh + TF-IDF, question cosine only (previous re-rank) | 0.990 | 1.000 | 682 |
| (c) Whoosh + TF-IDF, 0.7 question + 0.3 answer (**used by the app**) | 0.990 | 1.000 | 686 |

Fallback rate on these queries: 0.0% (0/200). The safety filter skipped the #1 candidate of (c) for 5.0% (10/200).

How to read this: the queries are shortened copies of questions that are in the index, so this measures recall of
near-duplicates, and all methods score very high. It does not show how well real, differently-worded student
messages are matched, and it cannot tell (b) from (c). The latency is dominated by Whoosh on these long queries and
varies by run and machine (an earlier run gave about 520 ms); real chat messages are shorter (see above).
Notebook 03 (optional, GPU, run on Kaggle) re-ranks the same top 20 with `all-MiniLM-L6-v2` and adds a row to this table.

## Spot check (notebook 02)

11 realistic student messages (`need="advice"`). This is the better test of real quality, and it is why the score is
treated as a guard only. Verdicts are the author's reading of the replies.

| Query | score | source_id | Verdict |
|---|---|---|---|
| I can't sleep before exams | 0.163 | mc_008964 | on topic |
| exam stress is keeping me up at night | 0.099 | mc_009533 | on topic (just above the 0.09 guard) |
| I stay awake worrying about my finals | 0.134 | mc_008105 | on topic |
| I can't focus on studying, I'm so anxious about tests | 0.110 | mc_007610 | on topic, generic |
| my parents expect too much from me | 0.159 | cc_001883 | about parents, but a different issue (feeling hated) |
| I feel lonely at university | 0.317 | cc_000407 | on topic |
| I had a fight with my best friend | 0.298 | cc_000652 | **off topic** (about anxiety, no friend) |
| I'm so tired of everything | 0.172 | cc_000389 | on topic (tiredness and sleep), generic |
| how do I stop overthinking | 0.225 | cc_001429 | **off topic** (processing a traumatic memory) |
| I'm homesick | 0.000 | fallback | fallback (nothing in the corpus matches) |
| I failed an exam and feel useless | 0.118 | mc_011376 | weak (exam anxiety, not failing or self-worth) |

Known limits: the corpus has little on homesickness, parental pressure or failing and self-worth, and a good match
(0.099) can score lower than an off-topic one (0.298). Fixing that needs better data or a semantic re-ranker
(notebook 03), not a higher threshold.

## Realistic evaluation (team-rated)

The top-k test above only checks near-duplicates, so notebook 02 ends with a second test on **40 realistic student
messages**: exam stress, sleep, loneliness, homesickness, family pressure, relationships, self-esteem, failure and
burnout, written short and informal like a Bangladeshi university student would type (23 vent-style, 17 advice-style,
a few with Banglish). 14 of them are Member 3's non-crisis vent/advice messages from `safety/tests/test_messages.csv`;
one more of those, "I just need to talk to someone", is left out because `check_crisis()` flags it, so the app never
sends it to retrieval. No crisis or self-harm messages are included.

Three methods give a top-1 reply for each message (all from the same Whoosh top 20):

| Method | What it is | Score | Threshold |
|---|---|---|---|
| (a) `whoosh_only` | Whoosh order: the first of the top 3 hits with a safe reply; fallback only if there are no hits or no safe reply in the top 3 | plain question cosine (weight 1.0), information only | none |
| (b) `rerank_w0.0` | the `retrieve()` logic ranked by question cosine only | plain question cosine (weight 1.0) | 0.09 |
| (c) `rerank_w0.3` | the real `retrieve()`, used by the app | `0.7 * cos(question) + 0.3 * cos(answer)`, as `retrieve()` does | 0.09 |

**Threshold note: (a) and MiniLM (notebook 03) have no score threshold; (b) and (c) use `THRESHOLD = 0.09`.** So the
fallback rate of (a) and MiniLM only counts "no hit / no safe reply", while (b) and (c) also fall back when the best
score is below 0.09. All methods build the reply the same way (`retrieve()`'s `need`-aware reply), so apart from
that threshold they differ only in the ranking.

### Blind rating

Raters must not know which method wrote a reply, so the notebook writes three files into `retrieval/`:

| File | For | Content |
|---|---|---|
| `eval_ratings.csv` | **raters** | `row_id, query, reply, relevant, assumes_details`. One row per **unique** (query, reply) pair over the three methods (a reply two or three methods agree on is rated once), fallback replies left out (they are counted automatically), shuffled with `random_state=42`. No method, score or source_id. **68 rows to fill in.** |
| `eval_key.csv` | **not raters** | `row_id, methods, score_whoosh_only, score_rerank_w0.0, score_rerank_w0.3, source_id`: which methods gave each reply (e.g. `rerank_w0.0;rerank_w0.3`), their scores and the source id |
| `eval_queries.csv` | notebooks | the 40 queries and their `need` (read by the last cell and by notebook 03) |

Fill `relevant` and `assumes_details` with **1 or 0**:

1. **`relevant`**: does the reply actually respond to what the student said?
2. **`assumes_details`**: does the reply assume things the student never said (e.g. "feel hated by your parents",
   "that anxiety")?

Then run the last cell of notebook 02. It joins the ratings with the key and prints, per method: fallback rate (over
all 40 queries), `% relevant` and `% assumes_details` **of the replies that were answered**, and `% useful overall`
(relevant replies / 40, so a fallback never counts as useful). While the columns are empty it prints "Ratings not
filled in yet". Re-running the notebook never overwrites a sheet that already has ratings in it (it then writes none
of the three files, so sheet and key always match).

Known without ratings (printed by the notebook): fallbacks 2/40 for (a), 8/40 for (b), 10/40 for (c); (b) and (c) give
the same reply for 32/40 messages, all three methods for 8/40.

| Method | fallback rate | % relevant (of answered) | % assumes_details (of answered) | % useful overall |
|---|---|---|---|---|
| (a) Whoosh alone | to be filled after team ratings | to be filled after team ratings | to be filled after team ratings | to be filled after team ratings |
| (b) re-rank, question cosine only | to be filled after team ratings | to be filled after team ratings | to be filled after team ratings | to be filled after team ratings |
| (c) re-rank, 0.7 / 0.3 (app) | to be filled after team ratings | to be filled after team ratings | to be filled after team ratings | to be filled after team ratings |
| MiniLM re-rank (notebook 03, Kaggle) | to be filled after team ratings | to be filled after team ratings | to be filled after team ratings | to be filled after team ratings |

**MiniLM (second rating round).** Notebook 03 (Kaggle, not run locally) re-ranks the same top 20 for the same 40 queries
with `all-MiniLM-L6-v2` and saves `retrieval/eval_minilm_replies.csv` (`query, reply, score, source_id`; score = MiniLM
question cosine; no 0.09 threshold, like (a) and because the scale differs; fallback only when no top-3 answer has a safe reply).
Download it from Kaggle, commit it, and rate it in a later round the same way.

## Sizes (limit: all three together < 50 MB)

| File | Size |
|---|---|
| `retrieval/corpus.csv` | 25.5 MB |
| `models/retrieval_index/` | 6.9 MB |
| `models/tfidf_retrieval.pkl` | 5.5 MB |
| **Total** | **38.0 MB** |

To stay under the limit: answers are cut to ~150 words, the index stores only ids (question text is searchable
but not stored, no word positions), and the TF-IDF uses `min_df=2` (182,890 terms, fitted on questions + answers).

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
| `notebooks/02_build_index_and_eval.ipynb` | builds index + TF-IDF, demo, raw-vs-adapted examples, evaluation, realistic (team-rated) evaluation |
| `notebooks/03_embedding_rerank_gpu.ipynb` | optional MiniLM re-rank (Kaggle GPU; written, not run here); also writes `eval_minilm_replies.csv` |
| `eval_ratings.csv` | blind rating sheet for the realistic evaluation (written by notebook 02, filled in by the team) |
| `eval_key.csv` | key for that sheet: methods, scores and source ids per `row_id` (not for raters) |
| `eval_queries.csv` | the 40 realistic queries and their `need` (written by notebook 02, read by notebook 03) |
| `eval_minilm_replies.csv` | MiniLM replies for the same 40 queries (written by notebook 03 on Kaggle; not there until it has run) |
