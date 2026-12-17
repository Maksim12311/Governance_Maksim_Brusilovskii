# Privacy-Compliant AI Recommendation System

Smart Information Systems Engineering — Unit 10: AI Governance

## 1. Project overview

This educational project demonstrates three governance patterns inside a working Python recommendation system. A small fitted classifier learns the proportion of users who prefer sports content in each age-band/postcode-band group. It recommends sports or general entertainment content; it is not used for credit, hiring, education, medical decisions or other consequential purposes.

The 24 sample users are entirely synthetic. The application is a local, single-process prototype, not a deployed service. It has no third-party data transfers or external APIs.

## 2. Legal scope

The scope below assumes a future EU deployment processing real personal data for the stated purpose. The current synthetic demonstration is designed to illustrate the controls, not to assert that synthetic records themselves are personal data. Article mappings follow the course material (SISE Unit 10, slides 9–14, 35–36, 43 and 54).

| Law | Scope and rationale |
| --- | --- |
| GDPR — Regulation (EU) 2016/679 | Primary design framework. A real version would process personal data (identifiers, preferences, age and postcode). Purpose limitation, data minimisation, a lawful basis, privacy by design and data-subject rights are relevant. The prototype assumes consent for both training and personalisation. |
| AI Act — Regulation (EU) 2024/1689 | A real AI deployment would require an assessment of its intended use and applicable obligations. This entertainment recommender is not designed for an Annex III high-risk use. High-risk training-data duties in Article 10 are a design reference, not asserted to be mandatory for this prototype. |
| Cyber Resilience Act — Regulation (EU) 2024/2847 | No product with digital elements is being commercially placed on the market in this exercise. Reassess if the code becomes a distributed commercial product. |
| Data Act — Regulation (EU) 2023/2854 | No connected product, related device service or cloud data-processing service is supplied. No Data Act-specific duties are implemented here. |
| Product Liability Directive — Directive (EU) 2024/2853 | The local academic demo is not commercially supplied as a product. Reassess product liability and national implementation before commercial distribution. |

This is a technical coursework scope, not a complete legal compliance assessment. In a real deployment, the lawful basis, consent interface, legal exceptions, risk classification and retention periods must be assessed separately.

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

The training pipeline uses an explicit feature allow-list. It removes names, emails, raw IDs and all free text, replaces user IDs with HMAC-SHA256 pseudonyms, generalises ages into five-year bands and postcodes into two-digit regions, and checks that every age/postcode group contains at least ten distinct subjects. Training fails closed if any group fails this check. The model learns only from the generalised features and the synthetic preference label; the pseudonym is used for lineage, not prediction.

This is a limited k-anonymity-style check of selected quasi-identifiers, not proof of anonymisation. Pseudonymised records remain personal data in a real deployment. Removing free text entirely is a deliberate alternative to text scrubbing because this model does not need text. The secret key is generated at runtime and never committed to the repository.

### Pattern 10 — Rights Request Workflow

The system registers a request, computes a one-calendar-month response deadline, verifies identity with a randomly generated per-user token, locates data across its known stores, performs the action and returns a structured response. Each step is recorded in a request-event history. The supplied token is not stored in plaintext.

- **Access:** returns the user's own profile, derived training record, logical backup records and whether the subject was used in the active model. The response is JSON serialisable.
- **Erasure:** removes live data, credentials and derived training records. Logical backups are queued for purge. If the person contributed to the active model, it is immediately retired and a fresh fit is scheduled. A request remains pending until maintenance completes.
- **Objection:** blocks the selected purpose, overriding prior permission. A training objection removes the derived training record and retires the affected model; an objection to personalisation blocks recommendations.
- **Maintenance:** removes queued backup copies and refits the classifier from currently permitted, de-identified records. If the group-size check fails, the old model remains unavailable and the follow-up remains pending.

The example accepts all valid erasure and objection requests; it does not implement legal exceptions or adjudication. It records a deadline and prepares a response synchronously, but does not implement email delivery or a deadline monitoring service.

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

Private attributes hold internal state. Small methods separate responsibilities without unnecessary inheritance. The demo and sample-data factory are simple entry points.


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

All stores, credentials, logical backup snapshots, event histories and model state exist in memory. Maintenance is explicitly invoked in the demo; there is no real scheduled backup service, persistent database, production authentication, network API or access-controlled key vault. Internal methods are trusted application code, not public endpoints. A production system would need durable request and model-lineage records, access control across storage, protected secrets, actual backup retention/purge and restore policies, operational monitoring, authenticated user interfaces and a documented legal basis and retention policy. The toy classifier is not a validated or fairness-tested production model. No real personal data should be entered in this demonstration.

## 9. References

- SISE Unit 10 Slides AI Governance, Dr. Yi-Yu (Bruce) Liu, 2026: slides 9–14, 33, 35, 36, 43, 54–55.
- General Data Protection Regulation (EU) 2016/679: https://eur-lex.europa.eu/eli/reg/2016/679/oj
- Artificial Intelligence Act (EU) 2024/1689: https://eur-lex.europa.eu/eli/reg/2024/1689/oj

