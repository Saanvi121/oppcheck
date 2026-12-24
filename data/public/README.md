# Public data (not committed)

This folder holds openly licensed data downloaded by script, used **only to train the text classifier**, never as verification evidence.

Planned source: the public "Real or Fake Job Posting" dataset (EMSCAD, about 18k US job ads, roughly 5% labelled fraudulent). Downloaded 2026-12-24 from Kaggle ("Real / Fake Job Posting Prediction", originally the EMSCAD corpus from the University of the Aegean). Place `fake_job_postings.csv` here and run `python scripts/train_classifier.py`. Check the dataset page for its licence before redistributing; the CSV is not committed.

Known limitation: these are US job ads, not Indian student opportunities, so we report the classifier's performance drop on our own pack (domain shift).
