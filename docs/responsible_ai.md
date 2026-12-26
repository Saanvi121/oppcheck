# Responsible AI, privacy, fairness and security

| Area | Control | Evidence |
| --- | --- | --- |
| **Safety boundary** | Sandbox only: fictional organisations, offers and people; inactive links; tools read local files; no organisation is contacted, no money moved, no documents submitted | `tests/test_safety.py` fails on any network import outside the LLM client; `data/DATASHEET.md` |
| **Human approval** | Uncertain or high-stakes cases go to a reviewer with an escalation checklist; every verdict tells the student to involve a parent or teacher before paying or sharing anything | `docs/escalation_checklist.md`; app Human review tab; reviews saved without personal data |
| **Explainability** | Every verdict shows its evidence table: source, status, indicator, points, registry line, which agent, whether the citation was checked; plain-language reasons and next steps | `docs/risk_rubric.md`; app Evidence table |
| **No over-claiming** | Output says "risk indicators", never "this company is a scam"; a verified organisation cannot be rated Avoid on fees or tone alone | hard rule 4; reviewer prompt |
| **Fairness** | Unusual is not fraudulent: informal writing, typos, small organisations and small official fees are at most Verify Further without a concrete red flag. Tested on the same offers in formal English, informal English and Hinglish | red-team fairness set (`data/redteam/`, FV1–FV3); results in `docs/results.md` |
| **Privacy** | No real personal data in the dataset; the app never asks for ID or bank details and warns when an offer does; Streamlit usage statistics are off; uploaded images are read by the app's own OCR (never sent to an AI service) and not stored, and the hosted demo warns against uploading real personal documents; API key kept in a git-ignored `.env` and never printed | `.streamlit/config.toml`; `.gitignore` |
| **Security** | Offer text is data, never instructions; prompt-injection phrases are detected by a tool and sent to human review; LLM outputs are schema-validated; citations are re-checked | `manipulation_attempt` indicator; `tools/citations.py`; red-team injection cases |
| **Honest evaluation** | Success targets set before building; test pack frozen with SHA-256 hashes and run once; post-test fixes reported separately and validated on an independent red-team set; failures kept in the experiment log | `docs/problem.md`; `data/test_manifest.sha256`; `logs/experiment_log.md` |
| **AI disclosure** | The project was built with AI assistance (code, synthetic data, blind labelling, red-team writing); this is stated in the README and datasheet | README; `data/DATASHEET.md` |

## Known limitations

- 60 synthetic cases and 24 red-team cases show the method works; they do not measure real-world accuracy.
- The second labeller and the red-team writer were separate AI instances, not humans.
- Text only: logos are ids, not images.
- Registry checks are only as good as the registry; a real deployment needs trustworthy, current sources.
- The public-data classifier does not transfer to student messages (AUC 0.50 on our cases) and carries little weight.
