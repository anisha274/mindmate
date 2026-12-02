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
**Data:** ESConv seeker messages labelled by the next supporter strategy (vent / advice; `Question`, `Self-disclosure`, `Others` dropped, see `labels.py`), 296 hand-written `task` messages (incl. 40 Banglish), plus about 115 hand-written vent/advice requests weighted x6: English and Banglish, including **refusals / negation** labelled `vent` ("I don't want to do this", "ami egula korte chai na"). About 10,750 messages in total.
**Model:** TF-IDF (1-2 grams, min_df=2) + MultinomialNB (`fit_prior=False`), scikit-learn 1.6.1, 80/20 split grouped by ESConv dialogue. Accuracy **0.596**, macro-F1 **0.663** (task F1 0.887, vent 0.678, advice 0.424; measured after adding the 114 Banglish/refusal examples). ESConv-only accuracy 0.58. Plot: `confusion_matrix.png`.
**What got confused:** vent vs advice (519 advice predicted as vent, 321 vent as advice). The label is the supporter's next reply, which the student's words alone do not fully decide. `task` is rarely confused, but it is partly easy because the examples are short and written by one person.
**Unclear:** `CONFIDENCE_THRESHOLD = 0.70`. Explicit requests ("give me an exercise", "I just want someone to listen") are answered directly; plain feeling statements mostly stay `unclear` and get the follow-up question. Accuracy on answered messages is 0.76.
**Banglish / refusals:** after the live-site report, negations ("korte chai na", "I dont want to do these") and Banglish venting ("ami kotha bolte chai") are now `vent`; "amake kichu korte dao" stays `task`. These exact sentences were *not* put in the training data.

**Limitations:** ESConv is English only, so Banglish is learned only from small hand-written sets and works for common phrasings, not every spelling. Very short Banglish like "poramorsho dao" (2 words) is still wrongly `task` because "dao" is frequent in the task examples.
