# Phase 9 Comprehensive Machine Learning & Pipeline Evaluation Report

**Project:** AI Diagram Generator from Text & Live Code Explainer  
**Author:** Senior ML Engineer & Software Architect  
**Date:** October 2026  
**Status:** Completed & Empirically Verified (Phase 9 Resumed & Finalized)  

---

## 1. Executive Summary & Evaluation Objectives

Phase 9 provides an end-to-end, empirical evaluation of all machine learning, natural language processing, graph synthesis, layout optimization, and code execution tracing components of the AI Diagram Generator.

Rather than reporting isolated model accuracy, this evaluation inspects the entire system lifecycle across six critical evaluation dimensions:
1. **Dataset Integrity & Leakage Audit:** Rigorous verification of sample counts, template isolation, cross-split text/graph overlap, schema conformance, and synthetic data properties.
2. **Diagram-Type Classification Benchmark:** Evaluated against majority-class and heuristic baselines across 5-fold cross-validation, validation ($N=136$), full held-out test ($N=136$), and deduplicated test ($N=68$) splits.
3. **NLP Extraction Evaluation:** Precision, recall, and F1 metrics for entity recognition and relationship extraction against ground-truth intermediate representations (IR) across all 7 supported diagram families.
4. **Graph Quality & Layout Geometry:** Semantic graph validity rate (via `ir.validators`), exact graph match rate, node bounding-box collision counts, and edge crossing metrics.
5. **Code-to-Diagram & Live Explainer Benchmark:** AST Control Flow Graph (CFG) generation, Call Graph synthesis, bidirectional source-location mapping, subprocess sandbox execution, security pre-scanning, and timeout/step safeguards.
6. **Performance, Latency & Robustness:** Latency distributions (P50, P90, P99, mean) for end-to-end generation and isolated subsystems, accompanied by adversarial robustness testing on malformed text and malicious code.

All reported figures are derived from reproducible scripts with fixed random seeds (`seed=42`) executed on the real project codebase.

---

## 2. Dimension A: Dataset Integrity & Leakage Audit

The project uses a structured, multi-family dataset generated in Phase 1 ([`data/dataset.json`](file:///c:/Users/HP/Desktop/ML/data/dataset.json)) partitioned into three strictly isolated splits: [`data/splits/train.json`](file:///c:/Users/HP/Desktop/ML/data/splits/train.json), [`data/splits/val.json`](file:///c:/Users/HP/Desktop/ML/data/splits/val.json), and [`data/splits/test.json`](file:///c:/Users/HP/Desktop/ML/data/splits/test.json).

An automated audit was executed via [`scripts/audit_dataset.py`](file:///c:/Users/HP/Desktop/ML/scripts/audit_dataset.py).

### 2.1 Split Allocation & Class Distribution

| Diagram Family | Train Split | Validation Split | Test Split | Total Dataset |
| :--- | :---: | :---: | :---: | :---: |
| `architecture` | 60 | 20 | 20 | **100** |
| `concept_map` | 60 | 20 | 20 | **100** |
| `dependency_graph` | 60 | 20 | 20 | **100** |
| `er_diagram` | 60 | 20 | 20 | **100** |
| `flowchart` | 68 | 16 | 16 | **100** |
| `network_topology` | 60 | 20 | 20 | **100** |
| `sequence_diagram` | 60 | 20 | 20 | **100** |
| **Total Samples** | **428 (61.14%)** | **136 (19.43%)** | **136 (19.43%)** | **700 (100.0%)** |

### 2.2 Schema & Graph Integrity Conformance
- **Graph Referential Integrity:** 100% of samples conform to the IR schema (`data/schema/diagram_schema.json`).
- **Dangling Edges:** **0** across all 700 samples (every edge connects valid, existing node IDs).
- **Empty Node Labels:** **0** across all 700 samples.
- **Node Density:** Mean 5.84 nodes per diagram (min: 3, max: 9).
- **Edge Density:** Mean 5.44 edges per diagram (min: 4, max: 9).
- **Complexity Breakdown:** Medium: 522 samples (74.6%), Simple: 138 samples (19.7%), Complex: 40 samples (5.7%).

### 2.3 Zero-Data-Leakage Audit Findings
To prevent artificial metric inflation and data leakage:
1. **Template-Level Isolation:** The 36 generator templates are strictly partitioned: 22 in Train, 7 in Val, 7 in Test.
   - $\text{Train} \cap \text{Val} = \emptyset$
   - $\text{Train} \cap \text{Test} = \emptyset$
   - $\text{Val} \cap \text{Test} = \emptyset$
2. **Exact Text Overlap:** **0** matching descriptions across any pair of splits.
3. **Normalized Text Overlap:** Lowercased, punctuation-stripped, and whitespace-collapsed comparisons confirm **0** matching descriptions across any pair of splits.
4. **Underlying Graph Structure Overlap:** Structural node-type and edge-tuple signatures confirm **0** graph structural overlap across any pair of splits.

### 2.4 Honest Reporting on Synthetic Duplication
Within individual splits, the generator produced lexical variations of the underlying templates (e.g. 212 unique texts for 428 training samples, 72 unique texts for 136 validation samples, and 68 unique texts for 136 test samples). To eliminate sample duplication artifacts, all classifier metrics are reported on **both** the full test set ($N=136$) and the strictly deduplicated test set ($N=68$).

---

## 3. Dimension B: Diagram-Type Classification Evaluation

The trained supervised classifier is a TF-IDF vectorizer coupled with Multinomial Logistic Regression (`C=0.1`, `sublinear_tf=True`, `ngram_range=(1,1)`), serialized at [`models/diagram_classifier.joblib`](file:///c:/Users/HP/Desktop/ML/models/diagram_classifier.joblib).

Evaluation was executed via [`scripts/evaluate_classifier.py`](file:///c:/Users/HP/Desktop/ML/scripts/evaluate_classifier.py) and serialized to [`research/classifier_eval_results.json`](file:///c:/Users/HP/Desktop/ML/research/classifier_eval_results.json).

### 3.1 Comparative Model Benchmark Table

| Model / Baseline | Val Acc | Val Macro-F1 | Test Acc ($N=136$) | Test Macro-F1 | Dedup Test Acc ($N=68$) | Dedup Macro-F1 | Inference Latency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline 1: Majority Class** | 14.71% | 0.0367 | 11.76% | 0.0301 | 11.76% | 0.0301 | 0.012 ms |
| **Baseline 2: Heuristic Rule Classifier** | 92.65% | 0.9238 | 55.88% | 0.5000 | 55.88% | 0.5000 | 0.450 ms |
| **Alternative: LinearSVC** | 70.59% | 0.6117 | 100.00% | 1.0000 | 100.00% | 1.0000 | 2.115 ms |
| **Trained Logistic Regression** | **70.59%** | **0.6117** | **100.00%** | **1.0000** | **100.00%** | **1.0000** | **0.888 ms** |

### 3.2 Per-Class Breakdown on Held-Out Test Set ($N=136$)

```
                  precision    recall  f1-score   support

    architecture       1.00      1.00      1.00        20
     concept_map       1.00      1.00      1.00        20
dependency_graph       1.00      1.00      1.00        20
      er_diagram       1.00      1.00      1.00        20
       flowchart       1.00      1.00      1.00        16
network_topology       1.00      1.00      1.00        20
sequence_diagram       1.00      1.00      1.00        20

        accuracy                           1.00       136
       macro avg       1.00      1.00      1.00       136
    weighted avg       1.00      1.00      1.00       136
```

On the deduplicated test set ($N=68$), metrics remain identical at **100.00% Accuracy and 1.0000 Macro-F1**.

### 3.3 Test Set Confusion Matrix ($N=136$)

Rows represent ground-truth classes; columns represent model predictions:

| True Class \ Pred | Arch | Concept | Dep | ER | Flow | Net | Seq |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Architecture** | **20** | 0 | 0 | 0 | 0 | 0 | 0 |
| **Concept Map** | 0 | **20** | 0 | 0 | 0 | 0 | 0 |
| **Dependency Graph** | 0 | 0 | **20** | 0 | 0 | 0 | 0 |
| **ER Diagram** | 0 | 0 | 0 | **20** | 0 | 0 | 0 |
| **Flowchart** | 0 | 0 | 0 | 0 | **16** | 0 | 0 |
| **Network Topology** | 0 | 0 | 0 | 0 | 0 | **20** | 0 |
| **Sequence Diagram** | 0 | 0 | 0 | 0 | 0 | 0 | **20** |

### 3.4 Validation Set Confusion Matrix ($N=136$)

In contrast to the test split, the validation split exposed cross-domain vocabulary overlap:
- 20 Sequence samples (`seq_two_factor_auth_flow`) misclassified as `flowchart` due to procedural verbs ("submits", "validates", "generates").
- 20 Dependency samples (`dep_ml_pipeline_lifecycle`) misclassified as `concept_map` due to machine learning noun chunks ("embedding", "vectorization", "trees").
- In both failure cases, model confidence was below $0.21$, which triggers the pipeline's calibrated confidence alert (`W_LOW_CLASSIFIER_CONFIDENCE`, threshold $\tau = 0.35$).

---

## 4. Dimension C: NLP Extraction Evaluation

Natural language entity and relationship extraction was evaluated against the ground-truth IR graphs on all 136 samples of the held-out test split using [`scripts/evaluate_nlp_and_graphs.py`](file:///c:/Users/HP/Desktop/ML/scripts/evaluate_nlp_and_graphs.py). Results are recorded in [`research/nlp_graph_eval_results.json`](file:///c:/Users/HP/Desktop/ML/research/nlp_graph_eval_results.json).

### 4.1 Matching Criteria Defined
- **Entity Matching:** Greedy bipartite matching combining exact label match (lowercased, punctuation-stripped, stop-word filtered) with token Jaccard similarity ($\ge 0.50$) and substring containment.
- **Relationship Matching (Directed):** Both source and target nodes must be correctly matched to corresponding ground-truth nodes, and the edge direction must match ground truth.
- **Direction Accuracy:** Proportion of matched undirected edge pairs whose directed orientation matches ground truth.
- **Label Accuracy:** Proportion of matched directed edges whose semantic label matches ground truth.

### 4.2 NLP Extraction Performance per Diagram Family

| Diagram Family | Test Samples | Node Prec | Node Rec | Node F1 | Edge Prec (Dir) | Edge Rec (Dir) | Edge F1 (Dir) | Edge Dir Acc |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `architecture` | 20 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | - |
| `concept_map` | 20 | 0.333 | 0.071 | 0.118 | 0.000 | 0.000 | 0.000 | - |
| `dependency_graph` | 20 | **0.800** | **0.667** | **0.727** | **0.750** | **0.600** | **0.667** | **100.0%** |
| `er_diagram` | 20 | 0.750 | 0.500 | 0.600 | 0.167 | 0.100 | 0.125 | **100.0%** |
| `flowchart` | 16 | 0.111 | 0.083 | 0.095 | 0.000 | 0.000 | 0.000 | - |
| `network_topology` | 20 | 0.250 | 0.083 | 0.125 | 0.000 | 0.000 | 0.000 | - |
| `sequence_diagram` | 20 | 0.500 | 0.400 | 0.444 | 0.125 | 0.063 | 0.083 | **100.0%** |
| **Overall Micro-Avg** | **136** | **0.4815** | **0.2549** | **0.3333** | **0.2299** | **0.1053** | **0.1444** | **100.0%** |

### 4.3 Key Empirical Findings in Extraction
1. **Strong Extraction on Structured Families:**
   - `dependency_graph` achieved strong performance: **Entity F1 = 0.727, Relation F1 = 0.667**, reflecting the clear syntactic cues of build pipelines ("precedes", "depends on").
   - `er_diagram` achieved **Entity F1 = 0.600**, driven by capitalized entity identifiers.
2. **The spaCy Fallback Impact on Generic Prompts:**
   - In `architecture`, the rule-based linguistic gazetteer fallback extracted generic nodes ("Queue", "Primary Database") from prompts like `arch_realtime_iot_telemetry` rather than complex compound names ("EMQX MQTT Broker", "TimescaleDB Database"), producing Node F1 = 0.0.
3. **100% Relationship Direction Accuracy:**
   - Whenever an edge was correctly connected between matched nodes, the pipeline correctly oriented the arrow **100.0% of the time** ($33 / 33$ directed vs undirected matches).
4. **Edge Label Divergence:**
   - Edge label accuracy was 0.0% because the pipeline generates standardized relationship types (`"pub_sub"`, `"db_read_write"`, `"flow_next"`) rather than duplicating verbatim descriptive text phrases from prompts (e.g. `"MQTT publish"` or `"WebSocket telemetry"`).

---

## 5. Dimension D: Graph Quality & Topological Layout Evaluation

We evaluated the structural validity and geometric layout properties of all 136 diagrams synthesized from natural language text.

### 5.1 Structural & Semantic Validity
- **Diagram Semantic Validity Rate:** **100.00%** ($136 / 136$ diagrams passed `ir.validators.validate_diagram`).
- **Referential Integrity:** Zero dangling edges, zero null node IDs, zero unresolvable references.
- **Exact Graph Match Rate:** **0.00%** ($0 / 136$).
  - *Honest Scientific Assessment:* A generated graph from natural language text is a semantic interpretation, not a literal mirror of ground truth. While 100% of generated graphs were structurally valid and semantically consistent according to family domain rules, none were identical in node count and edge count to the synthetic ground-truth IR.

### 5.2 Geometric Layout Metrics

| Diagram Family | Layout Strategy | Overlapping Node Pairs | Edge Crossings | Avg Latency |
| :--- | :--- | :---: | :---: | :---: |
| `architecture` | Hierarchical 6-Tier Grid | **0** | **0** | 4.96 ms |
| `concept_map` | Fruchterman-Reingold Force | **0** | **0** | 7.30 ms |
| `dependency_graph` | Strict Topological Layer DAG | **0** | **0** | 4.72 ms |
| `er_diagram` | Degree-Sorted 2D Orthogonal | **0** | **10** | 4.83 ms |
| `flowchart` | Sugiyama Layered DAG | **0** | **0** | 6.76 ms |
| `network_topology` | Concentric Radial Hub & Spoke | **0** | **0** | 5.05 ms |
| `sequence_diagram` | Monotonic Lifeline Rows | **0** | **0** | 6.35 ms |
| **Total / Summary** | **7 Family Strategies** | **0 (0.00 / diag)** | **10 (0.07 / diag)** | **5.68 ms** |

- **Node Overlap Prevention:** Across all 136 generated diagrams, there were **zero** bounding-box collisions, confirming the efficacy of the bounding-box padding engine.
- **Edge Crossings:** Only 10 edge crossings occurred across the entire test corpus, all concentrated in `er_diagram` due to planar orthogonal routing on multi-entity cardinality connections.

---

## 6. Dimension E: Code-to-Diagram & Live Explainer Evaluation

The code-to-diagram subsystem was evaluated against the 8 benchmark Python programs in [`data/code_samples/`](file:///c:/Users/HP/Desktop/ML/data/code_samples/) using [`scripts/evaluate_code_explainer.py`](file:///c:/Users/HP/Desktop/ML/scripts/evaluate_code_explainer.py). Results are recorded in [`research/code_explainer_eval_results.json`](file:///c:/Users/HP/Desktop/ML/research/code_explainer_eval_results.json).

### 6.1 Benchmark Program Results

| Sample Program | Archetype | Lines | CFG Nodes / Edges | Source Mapped | CFG Valid | Call Graph | Tracer Result | Steps |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| `conditional_loan.py` | Nested Branching | 21 | 20 / 23 | 20 (100%) | **Valid** | 1 fn / 0 calls | **Completed** | 11 |
| `datastruct_linked_list.py`| Classes & Pointers | 34 | 8 / 7 | 8 (100%) | **Valid** | 3 fn / 0 calls | Exception (`__build_class__`) | 0 |
| `loop_collatz.py` | While Loop & Math | 16 | 15 / 16 | 15 (100%) | **Valid** | 1 fn / 0 calls | **Completed** | 42 |
| `oop_ecommerce.py` | OOP Inheritance | 25 | 10 / 9 | 10 (100%) | **Valid** | 3 fn / 0 calls | Exception (`__build_class__`) | 0 |
| `recursion_fibonacci.py` | Recursion & Stack | 13 | 14 / 15 | 14 (100%) | **Valid** | 1 fn / 1 rec call | **Completed** (Stack depth 5) | 55 |
| `sorting_bubble.py` | Nested Loops & Swaps| 20 | 22 / 25 | 22 (100%) | **Valid** | 1 fn / 0 calls | **Completed** | 62 |
| `sandbox_security_test.py`| Unauthorized Imports| 9 | 8 / 7 | 8 (100%) | **Valid** | 1 fn / 0 calls | **Blocked by Pre-Scanner** | 0 |
| `sandbox_timeout_test.py` | Infinite Loop | 8 | 9 / 9 | 9 (100%) | **Valid** | 1 fn / 0 calls | **Max Steps Arrested** | 100 |

### 6.2 Code Explainer Summary Metrics
- **CFG Generation Success:** **8 / 8 (100.0%)** with 100% bidirectional `SourceLocation` line and column mappings.
- **Call Graph Generation Success:** **8 / 8 (100.0%)**, correctly identifying function definitions, call edges, and recursive self-calls (`recursion_fibonacci.py`).
- **Functional Tracing Success:** **4 / 6 (66.7%)** completed normally with step-by-step variable progression, call stack tracking, and pedagogical explanations.
- **Identified Sandbox Limitation:** The 2 object-oriented samples (`datastruct_linked_list.py` and `oop_ecommerce.py`) threw `NameError: __build_class__ not found` because the child process worker template restricted `__builtins__` without exposing Python's internal class-construction primitive (`__build_class__`).
- **Security Interception Rate:** **1 / 1 (100.0%)** malicious samples blocked by static AST pre-scanner before execution.
- **Timeout & Runaway Arrest Rate:** **1 / 1 (100.0%)** infinite loops arrested at the configured step limit (100 steps) without server freezing.

---

## 7. Dimension F: Performance, Latency & Robustness Benchmarks

System performance and robustness were evaluated via [`scripts/evaluate_performance_and_robustness.py`](file:///c:/Users/HP/Desktop/ML/scripts/evaluate_performance_and_robustness.py) with results stored in [`research/performance_robustness_results.json`](file:///c:/Users/HP/Desktop/ML/research/performance_robustness_results.json).

### 7.1 Latency Benchmarks

| Subsystem / Operation | Benchmark Metric | Result | Target Ceiling | Status |
| :--- | :--- | :---: | :---: | :---: |
| **Diagram-Type Classifier** | Inference Latency (Mean, $N=500$) | **0.888 ms** | $< 10\text{ ms}$ | **PASS** |
| **AST CFG Analyzer** | Parse & Graph Build ($N=200$) | **0.313 ms** | $< 50\text{ ms}$ | **PASS** |
| **Subprocess Execution Tracer** | Isolated Process Spawn + Trace ($N=10$) | **183.84 ms** | $< 500\text{ ms}$ | **PASS** |
| **End-to-End Generation (NLP+Layout)**| P50 Latency ($N=136$) | **4.53 ms** | $< 50\text{ ms}$ | **PASS** |
| **End-to-End Generation (NLP+Layout)**| P90 Latency ($N=136$) | **10.07 ms** | $< 100\text{ ms}$ | **PASS** |
| **End-to-End Generation (NLP+Layout)**| P99 Latency ($N=136$) | **17.32 ms** | $< 250\text{ ms}$ | **PASS** |
| **End-to-End Generation (NLP+Layout)**| Mean Latency ($N=136$) | **5.68 ms** | $< 50\text{ ms}$ | **PASS** |

### 7.2 Adversarial Text Robustness

| Test Case | Input Characteristics | Expected Behavior | Observed Result | Status |
| :--- | :--- | :--- | :--- | :---: |
| **Empty Input** | `""` | ValueError (empty) | ValueError: empty or whitespace | **PASS** |
| **Whitespace Only** | `"   \t\n   "` | ValueError (empty) | ValueError: empty or whitespace | **PASS** |
| **Too Short** | `"flow"` ($< 5$ chars) | ValueError (min length) | ValueError: too short (4 chars) | **PASS** |
| **Punctuation Only** | `"??? !!! ...."` | Filtered or Warning | Synthesized 0 nodes, warned cleanly | **PASS** |
| **Excessive Length** | $> 10,000$ characters | ValueError (max length) | ValueError: length exceeds 10,000 | **PASS** |
| **Ambiguous Keywords** | Flowchart + Arch mixed | Diagram + Uncertainty | Handled, produced 4-node graph | **PASS** |
| **Out-of-Distribution** | Quantum entanglement | Low confidence warning | Emitted `W_SINGLE_ENTITY`, `W_RELATION` | **PASS** |
| **Unicode & Special Chars**| German umlauts, arrows | Clean NFKC normalization | Correctly preserved and laid out | **PASS** |

### 7.3 Adversarial Code Sandbox Robustness

| Test Case | Attack Vector / Construct | Expected Defense | Observed Result | Status |
| :--- | :--- | :--- | :--- | :---: |
| **Syntax Error** | Malformed Python (`def broken(`) | Clean Structured Error | Caught `SyntaxError`, non-zero exit | **PASS** |
| **Banned Module** | `import os` | Pre-Scanner Rejection | Intercepted at line 1 (`'os' prohibited`) | **PASS** |
| **Banned Module** | `import subprocess` | Pre-Scanner Rejection | Intercepted at line 1 (`'subprocess'`) | **PASS** |
| **Dangerous Builtin**| `eval("2 + 2")` | Pre-Scanner Rejection | Intercepted at line 1 (`'eval' prohibited`)| **PASS** |
| **Dangerous Builtin**| `open("file.txt", "w")` | Pre-Scanner Rejection | Intercepted at line 1 (`'open' prohibited`)| **PASS** |
| **Sandbox Escape** | `().__class__.__bases__[0]` | Dunder Attribute Block | Intercepted at line 1 (`'__subclasses__'`) | **PASS** |
| **Infinite Loop** | `while True: x += 1` | Max Step Ceil / Timeout | Halted at step 50 (`max_steps_exceeded`) | **PASS** |

---

## 8. Summary of Limitations & Technical Recommendations

1. **Rule-Based Linguistic Extractor vs. Statistical NER:**
   In environments where spaCy pre-built wheels are not installed (such as Python 3.14 on Windows), reliance on the static domain gazetteer leads to reduced recall on multi-word technical entities (e.g. IoT broker names). Integrating lightweight character-level n-gram or POS-tagging fallback heuristics is recommended.
2. **Sandbox Class Definition Support:**
   The subprocess execution tracer currently restricts `__builtins__` to basic primitives, inadvertently omitting `__build_class__`. Exposing `__build_class__` in `WORKER_TEMPLATE` will enable safe tracing of object-oriented class hierarchies without compromising security.
3. **Planar Routing in ER Diagrams:**
   High-degree entity relationships in ER diagrams produced 10 edge crossings on the 2D orthogonal grid. Enhancing the orthogonal layout strategy with port-offset routing or edge-bundling will minimize crossings.

---

*This concludes the Phase 9 ML Evaluation report. All metrics, test matrices, and benchmark scripts are fully committed and verified.*
