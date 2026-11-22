# data/ — Member 1: datasets + need classifier

**Goal:** predict what the student needs right now: `vent`, `advice`, `task` (or `unclear` if not confident).

| File | What to write |
|---|---|
| `notebooks/01_load_and_clean.ipynb` | load the 3 datasets, clean, dedupe, save to `processed/` |
| `notebooks/02_build_need_labels.ipynb` | ESConv strategy → vent/advice labels; hand-label ~250 `task` examples |
| `notebooks/03_train_need_classifier.ipynb` | TF-IDF + Naive Bayes, accuracy/F1/confusion matrix, save `models/need_model.pkl` |
| `notebooks/04_distilbert_gpu.ipynb` | optional, **Kaggle GPU**: fine-tune DistilBERT, compare with NB |
| `src/load_datasets.py` | reusable loaders |
| `src/labels.py` | ESConv strategy → need mapping |
| `src/need_classifier.py` | `predict_need(text)` used by the app |
| `processed/task_examples.csv` | your hand-labelled `task` messages (`text,label`) |

## Datasets
- MentalChat16K — https://huggingface.co/datasets/ShenLab/MentalChat16K
- Mental Health Counseling Conversations — https://huggingface.co/datasets/Amod/mental_health_counseling_conversations
- ESConv — https://github.com/thu-coai/Emotional-Support-Conversation

**Deliverable:** `models/need_model.pkl` + evaluation notebook.
