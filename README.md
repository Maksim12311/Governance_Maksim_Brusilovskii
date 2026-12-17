# Privacy-Compliant AI Recommendation System

Smart Information Systems Engineering — Unit 10: AI Governance

## 1. Project overview

This project is an educational initiative to illustrate three types of governance within a functioning Python recommendation system. A small fitted classifier is able to determine the ratio of users who like sports content on each age-band/postcode-band. It makes recommendations for sports or general entertainment, but not for credit, employment, education or medical or other important reasons.

All of the sample users are completely artificial. This is not a deployed application, it is a prototype that is run on a local machine, with a single process. No third party data transfers or external APIs.

## 2. Legal scope

The scope below assumes a future EU deployment processing real personal data for the stated purpose

| Law | Scope and rationale |
| --- | --- |
| GDPR — Regulation (EU) 2016/679 | Primary design framework. A real version would process personal data (identifiers, preferences, age and postcode). Purpose limitation, data minimisation, a lawful basis, privacy by design and data-subject rights are relevant. The prototype assumes consent for both training and personalisation. |
| AI Act — Regulation (EU) 2024/1689 | A real AI deployment would require an assessment of its intended use and applicable obligations. This entertainment recommender is not designed for an Annex III high-risk use. High-risk training-data duties in Article 10 are a design reference, not asserted to be mandatory for this prototype. |
| Cyber Resilience Act — Regulation (EU) 2024/2847 | No product with digital elements is being commercially placed on the market in this exercise. Reassess if the code becomes a distributed commercial product. |
| Data Act — Regulation (EU) 2023/2854 | No connected product, related device service or cloud data-processing service is supplied. No Data Act-specific duties are implemented here. |
| Product Liability Directive — Directive (EU) 2024/2853 | The local academic demo is not commercially supplied as a product. Reassess product liability and national implementation before commercial distribution. |


## 3. Selected patterns and legal mapping

Exactly three Part 4 patterns are implemented, following the starter combination recommended on slide 54.

| Pattern | Law and articles | Implementation | Automated tests |
| --- | --- | --- | --- |
| 2 — Purpose-based Access (slide 35) | GDPR Art. 5(1)(b), 6, 25; Data Act Art. 5 is a conditional cross-reference in the lecture, not in scope here. | `governance/purpose_access.py` (`PurposeAccess`), `governance/system.py` (`train`, `recommend`) | `tests/test_purpose_access.py` |
| 3 — De-identify Before Training (slide 36) | GDPR Art. 4(5), 5(1)(c), 25, 32; AI Act Art. 10 as a high-risk design reference only. | `governance/deidentify.py` (`Deidentifier`), `governance/system.py` (`train`) | `tests/test_deidentify.py` |
| 10 — Rights Request Workflow (slide 43) | GDPR Art. 12, 15 (access), 17 (erasure), 21 (objection); Art. 7(3) is also relevant to withdrawal of consent in real systems. | `governance/rights.py` (`RightsWorkflow`), `governance/identity.py`, `governance/system.py` (`_export_user`, `_erase_user`, `_object`, `run_maintenance`) | `tests/test_rights.py` |

### Pattern 2 — Purpose-based Access

Each user has an explicit per-purpose permission. Training accepts only records with `model_training=True`; personalisation requires its own separate permission. Missing or non-boolean permission is denied. Unknown purposes raise an error. An objection overrides existing permission. Denied operations produce privacy-minimised event entries without raw identifiers.

### Pattern 3 — De-identify Before Training

An explicit feature allow list is employed in the training pipeline. It strips off names, emails, raw IDs and all free text, replaces user IDs with HMAC-SHA256 pseudonyms, normalizes ages into 5 year bands, normalizes postcode to 2 digit region, and enforces at least 10 unique subjects in each age/postcode band. If any group fails this check, training will fail closed. The model is only trained with the generalised features plus the synthetic preference label, and the pseudonym is not used for lineage, but for prediction.

This is only a limited k-anonymity check of specified quasi-identifiers, and is not a proof of anonymisation. In a real deployment, pseudonymised records continue to be personal data. If you do not want to scrub the text, it's a conscious decision not to do so, and a model that doesn't require text. The secret key is created at runtime, and not stored in the repository.

### Pattern 10 — Rights Request Workflow

The system registers a request, computes a one-calendar-month response deadline, verifies identity with a randomly generated per-user token, locates data across its known stores, performs the action and returns a structured response. Each step is recorded in a request-event history. The supplied token is not stored in plaintext.

- **Access:** returns the user's own profile, derived training record, logical backup records and whether the subject was used in the active model. The response is JSON serialisable.
- **Erasure:** removes live data, credentials and derived training records. Logical backups are queued for purge. If the person contributed to the active model, it is immediately retired and a fresh fit is scheduled. A request remains pending until maintenance completes.
- **Objection:** blocks the selected purpose, overriding prior permission. A training objection removes the derived training record and retires the affected model; an objection to personalisation blocks recommendations.
- **Maintenance:** removes queued backup copies and refits the classifier from currently permitted, de-identified records. If the group-size check fails, the old model remains unavailable and the follow-up remains pending.


## 4. Architecture

The project uses object-oriented programming and composition. Each class has a separate responsibility. `RecommendationSystem` coordinates the policy, de-identifier, identity verifier, model and rights workflow; the model is only fitted on prepared data.

| Class | Responsibility |
| --- | --- |
| `PurposeAccess` | Validate purposes and filter records by consent. |
| `Deidentifier` | Pseudonymise, generalise and validate training data. |
| `RecommendationModel` | Fit group probabilities and predict recommendations. |
| `IdentityVerifier` | Issue and verify identity tokens. |
| `RightsWorkflow` | Track and process rights requests. |
| `RecommendationSystem` | Coordinate data storage, training, serving and maintenance. |




```text
Synthetic user records + permissions
            |
            v
    Purpose-based access (2)
            |
            v
    De-identification + group-size gate (3)
            |
            v
    Fitted recommendation model
            |
            v
    Purpose-checked recommendation

Rights request workflow (10)
    -> verify token -> locate records -> act -> respond
    -> purge logical backups / retire model / retrain as necessary
```

## 5. Run locally

Python 3.10+; no third-party dependencies. CI uses Python 3.12.

From the repository root in a terminal:

```bash
python demo.py
python -m unittest discover -s tests -v
```

On Windows, use `py` in place of `python` if necessary.

Expected demo results:

- 24 synthetic users, 22 eligible training records.
- Access request completes and returns the subject's own data.
- Erasure request is initially `follow_up_pending`.
- Maintenance purges logical backups and retrains the model; erasure status becomes `completed`.
- No remaining live, training, backup or model references for the erased subject in the tracked stores.
- After another user's training objection, 20 eligible records remain.

## 6. Tests and continuous integration

The test suite includes 21 assertions-based test cases:

| Area | Tests | Examples |
| --- | ---: | --- |
| Purpose-based access | 6 | Consent filtering, fail-closed behaviour, purpose separation, objection override |
| De-identification | 7 | Allow-listed features, keyed pseudonyms, generalisation, small-group rejection, duplicate rejection |
| Rights workflow | 8 | Cross-user access denial, own-data export, erasure, backup purge, retraining, failed retraining, event logging, deadline |

GitHub Actions runs the complete test suite on every push and pull request. The workflow is stored at `.github/workflows/ci.yml`. All 21 tests passed locally when the project was prepared. The hosted CI run must be verified after uploading the repository.

## 7. Repository structure

```text
ai-governance-oop/
├── README.md
├── demo.py
├── governance/
│   ├── __init__.py
│   ├── purpose_access.py
│   ├── deidentify.py
│   ├── identity.py
│   ├── model.py
│   ├── rights.py
│   ├── system.py
│   └── sample.py
├── tests/
│   ├── __init__.py
│   ├── test_purpose_access.py
│   ├── test_deidentify.py
│   └── test_rights.py
├── .github/workflows/ci.yml
└── .gitignore
```

## 8. Limitations and future work

All stores, credentials, logical backup snapshots, event histories and model state are in memory. There's no scheduled backup support, persistent database, production authentication, network API or access-controlled key vault, just maintenance is expressly mentioned in the demo. Public endpoints are not trusted application code, it's internal methods. The elements of a production system would require durable request and model-lineage records, access control for storage, protected secrets, actural backup retention/purge and restore policies, operational monitoring, authenticated user interfaces, and a documented legal basis and retention policy. The toy classifier is not a validated or fairness-tested production model. This demonstration should not contain any real personal data.

## 9. References

- SISE Unit 10 Slides AI Governance, Dr. Yi-Yu (Bruce) Liu, 2026: slides 9–14, 33, 35, 36, 43, 54–55.
- General Data Protection Regulation (EU) 2016/679: https://eur-lex.europa.eu/eli/reg/2016/679/oj
- Artificial Intelligence Act (EU) 2024/1689: https://eur-lex.europa.eu/eli/reg/2024/1689/oj

