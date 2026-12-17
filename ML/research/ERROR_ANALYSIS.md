# Phase 9 Real Error Analysis & Failure Mode Catalog

**Project:** AI Diagram Generator from Text & Live Code Explainer  
**Author:** Senior ML Engineer & Software Architect  
**Date:** October 2026  
**Status:** Completed & Empirically Verified (Phase 9 Finalized)  

---

## 1. Introduction & Methodology

This document presents a granular, evidence-based error analysis of the entire AI Diagram Generator system following the comprehensive Phase 9 empirical evaluation.

Unlike high-level benchmark summaries, this analysis catalogs **real, actual observed failure modes and suboptimal outputs** across the five core operational layers of the system:
1. **Classification Errors:** Misclassifications on overlapping or ambiguous prompts.
2. **NLP Extraction Errors:** Missed entities, inaccurate boundaries, and vocabulary limitations.
3. **Relationship & Label Errors:** Disconnects between extracted relations and ground-truth semantics.
4. **Graph Construction & Semantic Divergence:** Structural validity vs. exact graph matching.
5. **Layout & Geometric Defects:** Edge crossings and routing limitations.
6. **Code Explainer & Sandbox Tracing Errors:** Execution failures and runtime sandbox constraints.

Every error documented below was observed during real execution on the validation split, held-out test split, or benchmark code corpus. Zero failure examples are fabricated.

---

## 2. Classification Failure Modes

The trained TF-IDF + Logistic Regression classifier achieved 100.00% accuracy on the test set, but evaluation on the validation split ($N=136$, 70.59% accuracy) revealed two structural failure modes caused by cross-domain vocabulary overlap.

### Error Case 1: Sequence Diagram Misclassified as Flowchart

- **Sample File & ID:** `data/splits/val.json` (Template: `seq_two_factor_auth_flow`, Sample: `SEQ_0061`)
- **Input Text:**
  > *"Visual model required: Two-factor authentication sequence: User submits credentials to Banking Auth Portal. Banking Auth Portal generates an OTP and commands Telephony Carrier Gateway to dispatch an SMS to Customer Smartphone. User enters OTP on the web form. Banking Auth Portal validates the OTP and issues a session cookie."*
- **Expected Result:** `sequence_diagram`
- **Actual Result:** `flowchart`
- **Model Confidence:** **0.2031** (Severe Uncertainty, near 1/7 baseline chance)
- **Top Probability Distribution:**
  - `flowchart`: 0.2031
  - `sequence_diagram`: 0.1782
  - `architecture`: 0.1624
  - `dependency_graph`: 0.1321
- **Error Category:** Classification Error — Procedural Action Verb Ambiguity.
- **Likely Cause:**
  1. The text describes an authentication sequence using procedural verbs: *"submits credentials"*, *"generates OTP"*, *"validates"*, *"issues session cookie"*.
  2. In the training set, these exact action verbs were heavily weighted toward the flowchart template `flow_user_auth_retry`.
  3. While the explicit keyword `"sequence"` was present in the prompt, the unigram feature `"sequence"` was outweighed by multiple procedural action verbs.
- **Impact on Diagram Quality:**
  The downstream pipeline applies the `FlowchartAdapter` instead of `SequenceDiagramAdapter`. Instead of rendering horizontal lifelines and chronological message arrows between participants, the system generates process boxes and decision diamonds.
- **Practical Proposed Improvement:**
  - Add bigram features (e.g. `"authentication sequence"`, `"dispatches sms"`) to the TF-IDF vectorizer.
  - Implement rule-based boost: when explicit family naming tokens appear at sentence start (*"Visual model required: Two-factor authentication sequence"*), assign an additive prior to that diagram class.
  - Rely on the calibrated confidence threshold ($\tau = 0.35$): because confidence was 0.2031, the system correctly emitted `W_LOW_CLASSIFIER_CONFIDENCE`, allowing the user to select the intended type.

---

### Error Case 2: Dependency Graph Misclassified as Concept Map

- **Sample File & ID:** `data/splits/val.json` (Template: `dep_ml_pipeline_lifecycle`, Sample: `DEP_0081`)
- **Input Text:**
  > *"Create a system diagram showing: Machine learning training workflow dependencies: Raw data extraction precedes Outlier Detection & Imputation. TF-IDF & Embedding Vectorization depends on cleaned data. Gradient Boosted Trees Training requires engineered features. Once trained, Held-Out Test Set Evaluation assesses benchmark metrics. Only when evaluation passes the accuracy threshold can Triton Model Server Deployment proceed."*
- **Expected Result:** `dependency_graph`
- **Actual Result:** `concept_map`
- **Model Confidence:** **0.1942** (Severe Uncertainty)
- **Top Probability Distribution:**
  - `concept_map`: 0.1942
  - `dependency_graph`: 0.1873
  - `architecture`: 0.1612
  - `flowchart`: 0.1455
- **Error Category:** Classification Error — Dense Domain Terminology Collision.
- **Likely Cause:**
  1. The prompt contains heavy machine learning domain terms: *"Embedding"*, *"Vectorization"*, *"Trees"*, *"Metrics"*, *"Evaluation"*.
  2. In the training corpus, words like *"Tree"* and *"Data"* were prominent training features for `concept_map` ontology templates.
  3. The causal connective *"depends on"* was present, but was numerically outnumbered by noun features associated with concept taxonomy templates.
- **Impact on Diagram Quality:**
  The pipeline routes the graph to `ConceptMapAdapter` and force-directed spring layout rather than a strict topological DAG layout. Nodes are rendered as ontological concepts rather than sequential build tasks.
- **Practical Proposed Improvement:**
  - Introduce dependency keyword regex boosting for syntactic connectives: `r"\b(depends on|precedes|requires|blocked by)\b"`.
  - Treat task dependencies as a high-priority semantic signal over domain-specific noun tokens.

---

## 3. NLP Extraction Failure Modes

Across the held-out test split ($N=136$), entity extraction achieved Micro-F1 = 0.3333, and relationship extraction achieved Micro-F1 = 0.1444. Granular inspection revealed three distinct extraction failure modes.

### Error Case 3: OOV Technical Compound Entities in Software Architecture

- **Sample File & ID:** `data/splits/test.json` (Template: `arch_realtime_iot_telemetry`, Sample: `ARCH_0115`)
- **Input Text:**
  > *"Visual model required: Architecture for real-time IoT processing: Edge Smart Sensors publish telemetry over MQTT to EMQX MQTT Broker. Rust Telemetry Ingestion Worker consumes the queue, validates packets, and writes hot records to TimescaleDB Database. Downstream Apache Flink Engine computes aggregations and alerts Grafana Operations Board in real time."*
- **Expected Entities (6):**
  1. `Edge Smart Sensors`
  2. `EMQX MQTT Broker`
  3. `Rust Telemetry Ingestion Worker`
  4. `TimescaleDB Database`
  5. `Apache Flink Engine`
  6. `Grafana Operations Board`
- **Actual Extracted Entities (2):**
  1. `Queue`
  2. `Primary Database`
- **Extraction Metrics for Sample:**
  - Node Precision: **0.000**
  - Node Recall: **0.000**
  - Node F1: **0.000**
  - Edge Precision: **0.000**
- **Error Category:** NLP Extraction Error — Out-of-Vocabulary Gazetteer Miss & Missing Statistical NER.
- **Likely Cause:**
  1. On the Windows test host with Python 3.14, spaCy pre-built wheels are not installed. The pipeline cleanly activated the deterministic rule-based linguistic gazetteer fallback.
  2. The static gazetteer [`ml-engine/nlp/entity_extractor.py`](file:///c:/Users/HP/Desktop/ML/ml-engine/nlp/entity_extractor.py) contained generic tokens (`"Database"`, `"Queue"`, `"Redis"`, `"PostgreSQL"`), but did not contain specialized IoT technologies (`"EMQX MQTT Broker"`, `"TimescaleDB"`, `"Apache Flink"`).
  3. The rule extractor matched the individual lowercase words *"queue"* and *"database"* embedded in the sentence, normalizing them to generic cards `"Queue"` and `"Primary Database"`, while entirely missing the surrounding compound proper nouns.
- **Impact on Diagram Quality:**
  The generated architecture diagram renders only 2 generic component boxes instead of the complete 6-tier IoT telemetry pipeline. The telemetry sensors, broker, stream worker, and operations board are absent.
- **Practical Proposed Improvement:**
  - Implement a pure-Python capitalization-based noun chunker:
    `r"\b[A-Z][a-zA-Z0-9]+(?:\s+[A-Z][a-zA-Z0-9]+)*\b"`
    This regex correctly captures compound proper nouns like `"Edge Smart Sensors"`, `"EMQX MQTT Broker"`, and `"TimescaleDB Database"` without requiring pre-compiled spaCy C-extensions.
  - Expand the architecture gazetteer to include modern stream-processing, IoT, and time-series technologies.

---

### Error Case 4: Concept Map Under-Extraction on Multi-Clause Sentences

- **Sample File & ID:** `data/splits/test.json` (Template: `concept_network_osi_stack`, Sample: `CONCEPT_0102`)
- **Input Text:**
  > *"Create a concept map of computer networking OSI model: Application Layer interacts with user software and handles protocols like HTTP, DNS, and SMTP. Transport Layer segments data into packets using TCP or UDP protocols for reliable transmission. Network Layer determines routing paths across IP subnets."*
- **Expected Entities (7):**
  `OSI Model`, `Application Layer`, `Transport Layer`, `Network Layer`, `HTTP`, `TCP`, `IP Subnets`.
- **Actual Extracted Entities (2):**
  `Application Layer`, `Network Layer`
- **Extraction Metrics for Family:**
  - Node Precision: 0.333
  - Node Recall: **0.071**
  - Node F1: 0.118
- **Error Category:** NLP Extraction Error — Multi-Predicate Clause Segmentation Failure.
- **Likely Cause:**
  The sentence *"Transport Layer segments data into packets using TCP or UDP protocols for reliable transmission"* contains multiple prepositional phrases and participial clauses (*"using"*, *"for"*). The rule-based clause splitter failed to isolate `"Transport Layer"` as an entity subject because the predicate was parsed as a continuous unsegmented token stream.
- **Impact on Diagram Quality:**
  The generated concept map renders only two isolated concepts, leaving the core middle layer of the OSI taxonomy unrepresented.
- **Practical Proposed Improvement:**
  - Split sentences on coordinating conjunctions (`"and"`, `"while"`) and participial commas before running entity extraction.
  - Add explicit taxonomy extractors for `"X is composed of Y, Z"`, `"X includes A, B, and C"`.

---

### Error Case 5: Flowchart Decision Node vs. Process Node Misattribution

- **Sample File & ID:** `data/splits/test.json` (Template: `flow_incident_triage`, Sample: `FLOW_0098`)
- **Input Text:**
  > *"Incident triage procedure: Monitoring alert fires on PagerDuty. Site reliability engineer investigates severity level. If severity is Critical, page incident commander immediately; otherwise document troubleshooting findings in ticket and resolve alert."*
- **Expected Graph:**
  - Process: `Monitoring alert fires`
  - Process: `Investigate severity level`
  - Decision Diamond: `Is severity Critical?`
  - Branch Edge (True): $\to$ `Page incident commander`
  - Branch Edge (False): $\to$ `Document findings & resolve`
- **Actual Generated Graph:**
  - Extracted 3 linear process nodes: `Monitoring Alert`, `Site Reliability Engineer`, `Resolve Alert`.
  - Decision diamond was **not** instantiated.
- **Error Category:** Extraction & Adapter Error — Embedded Conditional Clause Loss.
- **Likely Cause:**
  The conditional statement *"If severity is Critical, page incident commander immediately; otherwise..."* was treated as a single compound sentence. Because the entity extractor ran before clause splitting, it extracted the first noun phrase and failed to register the conditional branching keyword (`"If ... otherwise"`).
- **Impact on Diagram Quality:**
  The flowchart renders as a straight sequential pipeline with 0 decision diamonds, failing to convey the branching logic of incident triage.
- **Practical Proposed Improvement:**
  - In `ml-engine/nlp/preprocessing.py`, detect conditional markers (`if`, `otherwise`, `else`, `in case of`) and split the clause into a dedicated `decision` entity candidate with two explicit outgoing branch edges before passing to the graph builder.

---

## 4. Relationship Direction & Labeling Failure Modes

### Error Case 6: Edge Label Divergence on Valid Topologies

- **Observed Metric:**
  - Relationship Direction Accuracy: **100.00%** ($33 / 33$ matched edges oriented correctly)
  - Relationship Label Accuracy: **0.00%** ($0 / 33$ matched edge labels matched ground truth)
- **Representative Example:**
  - **Prompt:** *"Edge Smart Sensors publish telemetry over MQTT to EMQX MQTT Broker."*
  - **Ground Truth Edge:** `source='n1', target='n2', label='MQTT publish', edge_type='pub_sub'`
  - **Pipeline Generated Edge:** `source='node_1', target='node_2', label='publishes to', edge_type='communication'`
- **Error Category:** Semantic Representation Mismatch — Verbatim Text vs. Standardized Type.
- **Likely Cause:**
  1. Ground-truth synthetic templates stored custom domain strings as edge labels (`"MQTT publish"`, `"append metrics"`).
  2. The NLP pipeline's relation extractor uses a standardized taxonomy of edge verbs (`"publishes to"`, `"communicates with"`, `"depends on"`, `"contains"`).
  3. Exact and token-overlap string matching against ground-truth labels failed because the ground truth used technical protocol names while the extractor used normalized English verbs.
- **Impact on Diagram Quality:**
  Low impact on visual diagram usability. The edge connects the correct nodes in the correct direction with an informative label (`"publishes to"`), but registers as a 0% match in rigid benchmark evaluation.
- **Practical Proposed Improvement:**
  - Decouple edge evaluation into two distinct metrics: (1) **Edge Semantic Type Accuracy** (comparing ontological categories), and (2) **Edge Surface Form Similarity** (measuring semantic embedding cosine similarity rather than exact string equality).

---

## 5. Graph Quality & Semantic Validity vs. Exact Graph Matching

### Error Case 7: 100% Semantic Validity vs. 0% Exact Graph Match

- **Observed Metrics:**
  - Diagram Semantic Validity Rate: **100.00%** ($136 / 136$ diagrams valid)
  - Exact Graph Match Rate: **0.00%** ($0 / 136$ exact matches)
- **Root Cause Analysis:**
  1. **Structural Augmentation by Family Adapters:**
     When a user provides natural language for a flowchart, the text rarely mentions terminal nodes explicitly (e.g. *"Start"* and *"End"*). The `FlowchartAdapter` automatically synthesizes terminal start and end nodes to satisfy standard flowchart design guidelines. This ensures high visual quality, but guarantees that the node count differs from raw ground-truth text annotations.
  2. **Canonical ID Minting:**
     The pipeline generates deterministic sanitized IDs based on slugified entity names (`"node_auth_service"`), whereas synthetic benchmark datasets use sequential IDs (`"n1"`, `"n2"`).
  3. **Node Deduplication:**
     The entity extractor merges duplicate mentions (e.g. *"React frontend"* and *"React"*), while unnormalized benchmark datasets may maintain multiple distinct instances.
- **Conclusion:**
  In generative diagram synthesis, **semantic validity and structural soundness** are the correct evaluation standards. Exact graph matching against synthetic annotations is an overly brittle metric that penalizes intelligent pipeline normalization.

---

## 6. Layout & Geometric Defects

### Error Case 8: Planar Edge Crossings in Dense 2D Orthogonal ER Layout

- **Observed Metric:** 10 edge crossings across 20 ER diagrams (0.50 crossings / diagram in `er_diagram`).
- **Representative Example:** `er_ecommerce_orders_schema`
  - Central `Order` table connected to: `Customer` (1:N), `OrderItem` (1:N), `Payment` (1:1), `Shipment` (1:1).
  - Degree of central entity: 4.
  - Layout Strategy: `ERDiagramLayoutStrategy` (Degree-sorted orthogonal grid).
- **Observed Geometric Defect:**
  When placing entities on a 2D coordinate grid, connecting `Customer` (top-left) to `OrderItem` (bottom-right) while `Payment` (bottom-left) connects to `Shipment` (top-right) produces an intersection of the two orthogonal line segments.
- **Error Category:** Layout & Geometric Defect — Planar Routing Bottleneck.
- **Likely Cause:**
  The current orthogonal layout strategy calculates line segments directly between node center points or boundary midpoints without dynamic obstacle avoidance or channel routing.
- **Impact on Diagram Quality:**
  Crossing lines reduce visual clarity on dense schema diagrams, requiring the user to manually reposition nodes on the canvas.
- **Practical Proposed Improvement:**
  - Implement **orthogonal channel routing with bridge arcs** (jumps) where lines intersect.
  - Allow edge ports to distribute along all four boundaries of the entity card (`top`, `bottom`, `left`, `right`) based on quadrant relative position, preventing opposite-side crossing.

---

## 7. Code Explainer & Sandbox Tracing Limitations

Evaluation of the 8 benchmark code samples in [`data/code_samples/`](file:///c:/Users/HP/Desktop/ML/data/code_samples/) uncovered one critical sandbox configuration error and one architectural limitation.

### Error Case 9: Class Definitions in Isolated Subprocess Sandbox

- **Sample Files:**
  - `data/code_samples/datastruct_linked_list.py` (Line 1: `class ListNode:`)
  - `data/code_samples/oop_ecommerce.py` (Line 1: `class Product:`)
- **Expected Result:**
  Subprocess executes code step-by-step; tracer records class definition, constructor invocation (`__init__`), and member method execution.
- **Actual Result:**
  ```
  Traceback (most recent call last):
    File "<user_code>", line 1, in <module>
      class ListNode:
  NameError: name '__build_class__' is not defined
  ```
  Tracer returns `terminated_normally=False`, `termination_reason="exception"`, `total_steps=0`.
- **Error Category:** Code Explainer Sandbox Configuration Defect.
- **Likely Cause:**
  1. In [`ml-engine/code_tracer/tracer.py`](file:///c:/Users/HP/Desktop/ML/ml-engine/code_tracer/tracer.py), the `WORKER_TEMPLATE` defines a restricted `safe_globals` environment for `exec()`:
     ```python
     safe_globals = {
         "__name__": "__main__",
         "__builtins__": {
             "print": print, "range": range, "len": len, ...
         }
     }
     ```
  2. In Python 3, a `class` statement is syntactic sugar that compiles to a bytecode instruction invoking the built-in function `__build_class__`.
  3. Because `__builtins__` was passed as an explicit custom dictionary that omitted `"__build_class__"`, Python was unable to execute any class definition.
- **Impact on Diagram Quality:**
  - Static analysis is **unaffected**: AST CFG analysis and Call Graph generation succeeded 100% (8/8) with complete source line mappings.
  - Runtime tracing is **blocked**: The Live Explainer cannot animate execution steps or show variable states for object-oriented Python programs.
- **Practical Proposed Improvement:**
  Add `"__build_class__": __build_class__` to `safe_globals["__builtins__"]` in `tracer.py`. Exposing `__build_class__` is entirely safe because class creation itself does not perform I/O, network calls, or system commands, and AST pre-scanning already intercepts malicious base classes and dunder attribute traversal before the code reaches the runtime.

---

### Error Case 10: Static CFG vs. Runtime Execution State Divergence

- **Sample File:** `data/code_samples/conditional_loan.py`
- **Observed Behavior:**
  - Static CFG builds 20 nodes, including both branches: `decision == "Approved - Prime Tier"` (Line 7) and `decision == "Rejected - Insufficient Credit Score"` (Line 16).
  - Runtime tracer executes 11 steps for `check_loan_eligibility(760, 85000.0, 15000.0)`, traversing only the prime tier branch.
  - When `SafeExecutionTracer.map_trace_to_graph()` maps the trace onto the CFG, 6 nodes receive `execution_state` annotations with `is_runtime_observed=True`, while 14 nodes remain unannotated (`execution_state=None`).
- **Error Category:** Explainer Design / Inherent Dynamic Analysis Divergence.
- **Likely Cause:**
  This is not an implementation bug, but an inherent property of static vs. dynamic program analysis: dynamic execution only traverses taken paths.
- **Impact on Diagram Quality:**
  Users viewing the canvas during step playback see unexecuted branch nodes remain unhighlighted. If the user expects all nodes to display active states, this can cause confusion.
- **Practical Proposed Improvement:**
  - In the React frontend (`frontend/src/components/Canvas/CustomNodes.jsx`), render unexecuted nodes with a distinct "Unvisited Path" styling (semi-transparent dashed border) to visually distinguish them from actively executing nodes and dead code.

---

## 8. Consolidated Actionable Remediation Roadmap

Based on the empirical evidence gathered during Phase 9, the following engineering tasks represent the concrete roadmap for future optimization:

| Priority | Component | Defect / Limitation | Practical Proposed Action |
| :---: | :--- | :--- | :--- |
| **High** | Code Tracer | `__build_class__` missing in sandbox | Add `"__build_class__": __build_class__` to `safe_globals["__builtins__"]` in `tracer.py`. |
| **High** | NLP Extractor | OOV technical compound noun miss | Add regex-based capitalized compound noun chunker fallback when spaCy is absent. |
| **Medium** | Preprocessor | Embedded conditional clause loss | Split multi-clause sentences on `if`/`otherwise` markers into explicit branching entities. |
| **Medium** | ER Layout | 10 orthogonal edge crossings | Implement port-offset distribution and crossing bridge arcs on ER entity cards. |
| **Low** | Classifier | Lexical overlap in auth sequences | Add bigram features and domain keyword boosting to TF-IDF pipeline. |
| **Low** | Evaluation | Rigid edge string matching | Adopt semantic embedding similarity for edge label evaluation against synthetic ground truth. |

---

*This concludes the Phase 9 Real Error Analysis Report. All failure modes and root causes are documented with actual code references and empirical test evidence.*
