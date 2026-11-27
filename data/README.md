# Data module (Member 1: Ambia Khatun Bindu)

## Datasets
| Dataset | Use | Link |
|---|---|---|
| MentalChat16K (MIT) | main retrieval corpus | https://huggingface.co/datasets/ShenLab/MentalChat16K |
| CounselChat (MIT, 2,775 rows) | retrieval corpus (replaces Amod: Amod is gated and was built from CounselChat) | https://huggingface.co/datasets/nbertagnolli/counsel-chat |
| ESConv | need-classifier labels | https://github.com/thu-coai/Emotional-Support-Conversation |

`load_amod()` is kept (never rename functions) and returns the CounselChat data via `load_counselchat()`. Do not add Amod on top: duplicates.
`load_mentalchat16k()` / `load_counselchat()` keep the original capital letters (answers are shown to students); `clean_text()` lowercases, as in the original stub.

## Results (need classifier)
**Data:** ESConv seeker messages labelled by the next supporter strategy (vent / advice; `Question`, `Self-disclosure`, `Others` dropped, see `labels.py`), 296 hand-written `task` messages (incl. 40 Banglish), plus 76 hand-written vent/advice requests (incl. Banglish), weighted x6. About 10,700 messages in total.
**Model:** TF-IDF (1-2 grams, min_df=2) + MultinomialNB (`fit_prior=False`), scikit-learn 1.6.1, 80/20 split grouped by ESConv dialogue. Accuracy **0.59**, macro-F1 **0.66** (task F1 0.89, vent 0.68, advice 0.42). ESConv-only accuracy 0.58. Plot: `confusion_matrix.png`.
**What got confused:** vent vs advice (519 advice predicted as vent, 321 vent as advice). The label is the supporter's next reply, which the student's words alone do not fully decide. `task` is rarely confused, but it is partly easy because the examples are short and written by one person.
**Unclear:** `CONFIDENCE_THRESHOLD = 0.70`. Explicit requests ("give me an exercise", "I just want someone to listen") are answered directly; plain feeling statements mostly stay `unclear` and get the follow-up question. Accuracy on answered messages is 0.76.
**Limitation:** ESConv is English only, so Banglish is learned only from the small hand-written sets.
