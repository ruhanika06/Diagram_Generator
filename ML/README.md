# AI Diagram Canvas

AI Diagram Canvas uses React and React Flow for editing and FastAPI for local generation. The backend classifies prompts with a bundled TF-IDF and logistic regression model, extracts entities and relationships, validates the graph, and applies a family-specific layout. Python execution tracing is separate from multilingual source walkthroughs.

## Run locally on Windows

Install Python 3.14 and Node.js 24. In PowerShell at the project root:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install fastapi uvicorn "pydantic>=2,<3" networkx "scikit-learn==1.9.0" joblib numpy -r backend/requirements-code-parsers.txt
.\.venv\Scripts\python.exe backend\run.py
```

In a second PowerShell window at the project root:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open http://localhost:5173/. The backend health endpoint is http://127.0.0.1:8000/health. Keep both terminals open. The model is bundled, and spaCy with the en_core_web_sm model is an optional enhancement for entity extraction.

## Train and evaluate

Run from the project root. Use a separate output directory to preserve the bundled artifact.

```powershell
.\.venv\Scripts\python.exe ml-engine\training\train_classifier.py --data-dir data/splits --models-dir models/candidate --seed 42
.\.venv\Scripts\python.exe scripts\audit_dataset.py
.\.venv\Scripts\python.exe scripts\evaluate_classifier.py
```

The last command evaluates the current bundled model and writes research/classifier_eval_results.json. Compare candidates on validation data and reserve the test set for final evaluation. The existing 428/136/136 row splits contained 212/72/68 distinct normalized prompts, with zero exact cross-split overlap. This does not establish template independence. Re-evaluation of the bundled artifact measured 70.6% validation accuracy and 0.612 macro F1, compared with 100% accuracy and macro F1 on the shipped test split. These are dataset results and do not establish arbitrary-prompt accuracy.

## Test

```powershell
.\.venv\Scripts\python.exe -m pip install pytest httpx
.\.venv\Scripts\python.exe -m pytest
cd frontend
npm.cmd test -- --maxWorkers=1
npm.cmd run build
```

## Diagram semantics and limitations

Explicit if/otherwise flowcharts retain their stated branches and retry links. Sequence diagrams derive named participants and ordered messages, use dashed return arrows, and report unresolved clauses. Conditional guards are labels. UML combined fragment frames and activation bars are not implemented. ER tables render structured extracted fields, including explicitly declared keys and optionality. An entity-matching unique ID can be shown as an inferred primary key. Full relationship inference, junction tables and Crow's Foot notation are not implemented. Concept maps recognize additional proposition phrases. Explicit module dependencies keep circular edges visible and mark them as invalid. Explicit topology links preserve named devices and stated media; unstated links have no Ethernet or wireless assumption in this path.

Auto-detect reports the trained model score when available. Manual selection bypasses classification. Scores are not calibrated probabilities. Validation warnings and classification alternatives appear in Diagnostics. Architecture, CI/CD, and the legacy fallback paths still require review of the extracted components and relationships. No external model API is used.


## Audit findings

- The original sequence fallback linked gazetteer participants in order regardless of the stated sender and receiver. Sequence generation now uses an explicit message extractor and renders a chronological lifeline view.
- The ER renderer treated rendering metadata as fields and seeded example fields for empty tables. The renderer now accepts only structured field records.
- The dependency and network fallbacks can synthesize edges by device tier or list order. Explicit named links bypass those rules when the corresponding parser can resolve the prompt.
- The generation API originally derived confidence from entity scores. It now exposes classifier output separately from extraction and graph validation.
- PNG and SVG export previously inherited the current pan and zoom. Export now derives its frame from node bounds and adds a margin.
