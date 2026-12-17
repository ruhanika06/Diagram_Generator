#!/usr/bin/env python3
"""
AI Diagram Generator — Performance & Robustness Benchmark Evaluator.
Measures:
1. End-to-end generation latency (P50, P90, P99, Mean) across diagram families.
2. Individual subsystem latency (Classifier, Layout Engine, AST Parser, Tracer).
3. Robustness on edge cases (empty strings, length boundaries, ambiguous prompts, OOD).
4. Robustness on code inputs (syntax errors, security violations, runaway loops).
Saves results to research/performance_robustness_results.json.
"""

import sys
import json
import time
import statistics
from pathlib import Path
from typing import Dict, List, Any

# Add project root and ml-engine to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "ml-engine"))

import joblib
from ir.models import DiagramGraph, DiagramType
from ir.validators import validate_diagram
from nlp.pipeline import generate_diagram
from nlp.preprocessing import preprocess_text
from layout.engine import DiagramLayoutEngine
from code_tracer.security import AstSecurityScanner, SecurityViolationError
from code_tracer.ast_analyzer import AstCodeAnalyzer
from code_tracer.tracer import SafeExecutionTracer


def run_benchmarks():
    print("=" * 80)
    print("PHASE 9: PERFORMANCE & ROBUSTNESS BENCHMARKS")
    print("=" * 80)
    
    test_path = Path("data/splits/test.json")
    with open(test_path, "r", encoding="utf-8") as f:
        test_samples = json.load(f)
        
    results: Dict[str, Any] = {
        "latency": {},
        "robustness": {
            "text_inputs": [],
            "code_inputs": []
        }
    }
    
    # -------------------------------------------------------------
    # 1. End-to-End Generation Latency Across All 136 Test Samples
    # -------------------------------------------------------------
    print("\n[1/4] Benchmarking End-to-End Text-to-Diagram Generation Latency...")
    latencies_all = []
    family_latencies = {
        "flowchart": [],
        "architecture": [],
        "concept_map": [],
        "er_diagram": [],
        "sequence_diagram": [],
        "network_topology": [],
        "dependency_graph": []
    }
    
    # Warmup
    generate_diagram(test_samples[0]["text"])
    
    for s in test_samples:
        t = s["text"]
        fam = s["diagram_type"]
        t0 = time.perf_counter()
        _ = generate_diagram(t)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        latencies_all.append(elapsed_ms)
        family_latencies[fam].append(elapsed_ms)
        
    latencies_all.sort()
    p50 = statistics.median(latencies_all)
    p90 = latencies_all[int(len(latencies_all) * 0.90)]
    p99 = latencies_all[int(len(latencies_all) * 0.99)]
    mean_lat = statistics.mean(latencies_all)
    stdev_lat = statistics.stdev(latencies_all) if len(latencies_all) > 1 else 0.0
    
    results["latency"]["e2e_generation"] = {
        "total_queries": len(latencies_all),
        "mean_ms": round(mean_lat, 2),
        "std_ms": round(stdev_lat, 2),
        "min_ms": round(min(latencies_all), 2),
        "max_ms": round(max(latencies_all), 2),
        "p50_ms": round(p50, 2),
        "p90_ms": round(p90, 2),
        "p99_ms": round(p99, 2),
        "per_family_mean_ms": {k: round(statistics.mean(v), 2) for k, v in family_latencies.items()}
    }
    print(f"  Total Queries: {len(latencies_all)}")
    print(f"  Mean Latency:  {mean_lat:.2f} ms ± {stdev_lat:.2f} ms")
    print(f"  P50 / P90 / P99: {p50:.2f} ms / {p90:.2f} ms / {p99:.2f} ms")
    
    # -------------------------------------------------------------
    # 2. Subsystem Isolated Latencies
    # -------------------------------------------------------------
    print("\n[2/4] Benchmarking Subsystem Isolated Latencies...")
    
    # A. Classifier inference alone
    model_path = Path("models/diagram_classifier.joblib")
    classifier_ms = 0.0
    if model_path.exists():
        clf = joblib.load(model_path)
        sample_prompt = test_samples[0]["text"]
        for _ in range(20):
            clf.predict([sample_prompt])
        n_iters = 500
        t0 = time.perf_counter()
        for _ in range(n_iters):
            clf.predict([sample_prompt])
        classifier_ms = ((time.perf_counter() - t0) / n_iters) * 1000.0
        print(f"  Classifier Inference: {classifier_ms:.3f} ms / query")
        
    # B. AST CFG parsing alone
    sample_code = """def compute(x):
    total = 0
    for i in range(x):
        if i % 2 == 0:
            total += i
    return total
"""
    for _ in range(20):
        AstCodeAnalyzer.build_cfg(sample_code)
    n_iters = 200
    t0 = time.perf_counter()
    for _ in range(n_iters):
        AstCodeAnalyzer.build_cfg(sample_code)
    ast_cfg_ms = ((time.perf_counter() - t0) / n_iters) * 1000.0
    print(f"  AST CFG Parsing:      {ast_cfg_ms:.3f} ms / file")
    
    # C. Safe Tracer execution alone
    for _ in range(5):
        SafeExecutionTracer.trace(sample_code)
    n_iters = 10
    t0 = time.perf_counter()
    for _ in range(n_iters):
        SafeExecutionTracer.trace(sample_code)
    tracer_ms = ((time.perf_counter() - t0) / n_iters) * 1000.0
    print(f"  Isolated Execution:   {tracer_ms:.2f} ms / run (subprocess spawn + trace)")
    
    results["latency"]["subsystems"] = {
        "classifier_inference_ms": round(classifier_ms, 3),
        "ast_cfg_generation_ms": round(ast_cfg_ms, 3),
        "subprocess_tracer_ms": round(tracer_ms, 2)
    }
    
    # -------------------------------------------------------------
    # 3. Robustness on Natural Language Inputs
    # -------------------------------------------------------------
    print("\n[3/4] Evaluating Robustness on Malformed & Boundary Text Inputs...")
    
    edge_text_cases = [
        ("Empty String", "", "rejected_length"),
        ("Whitespace Only", "   \t\n   ", "rejected_length"),
        ("Too Short (< 5 chars)", "flow", "rejected_length"),
        ("Punctuation Only", "??? !!! ....", "rejected_length_or_words"),
        ("Very Long Text (> 10,000 chars)", "A system with React frontend and FastAPI backend. " * 300, "rejected_max_length"),
        ("Ambiguous Mixed Keywords", "Build a microservice architecture where user logs in, if password matches proceed to dashboard, otherwise retry login flow.", "handled_with_warning"),
        ("Out-of-Distribution Quantum", "Quantum entanglement protocol: Alice creates Bell state and sends qubit through beam splitter.", "handled_low_confidence"),
        ("Special Characters & Unicode", "Microservice architecture with \u00fcber-cache and node\u2192backend \u2605 messaging \u00a9 2026.", "handled_cleanly"),
    ]
    
    for case_name, text_val, expected_behavior in edge_text_cases:
        case_res = {
            "case_name": case_name,
            "input_preview": text_val[:60] + "..." if len(text_val) > 60 else text_val,
            "expected_behavior": expected_behavior,
            "passed": False,
            "details": ""
        }
        try:
            if case_name in ("Empty String", "Whitespace Only", "Too Short (< 5 chars)", "Punctuation Only"):
                try:
                    preprocess_text(text_val)
                    case_res["passed"] = False
                    case_res["details"] = "Failed: Expected ValueError for short/empty text but none raised."
                except ValueError as ve:
                    case_res["passed"] = True
                    case_res["details"] = f"Correctly rejected with ValueError: {str(ve)[:60]}"
            elif case_name == "Very Long Text (> 10,000 chars)":
                try:
                    preprocess_text(text_val)
                    case_res["passed"] = False
                    case_res["details"] = "Failed: Expected ValueError for >10k characters."
                except ValueError as ve:
                    case_res["passed"] = True
                    case_res["details"] = f"Correctly rejected length ceiling: {str(ve)[:60]}"
            else:
                graph = generate_diagram(text_val)
                warnings = [w.code for w in graph.warnings]
                case_res["passed"] = True
                case_res["details"] = f"Generated graph with {len(graph.nodes)} nodes, warnings: {warnings}"
        except Exception as ex:
            case_res["passed"] = False
            case_res["details"] = f"Unexpected exception: {type(ex).__name__}: {str(ex)}"
            
        status_str = "[PASS]" if case_res["passed"] else "[FAIL]"
        print(f"  {status_str} {case_name:<32}: {case_res['details']}")
        results["robustness"]["text_inputs"].append(case_res)
        
    # -------------------------------------------------------------
    # 4. Robustness on Code Inputs & Adversarial Code
    # -------------------------------------------------------------
    print("\n[4/4] Evaluating Robustness on Adversarial & Malformed Code Inputs...")
    
    code_edge_cases = [
        ("Python Syntax Error", "def broken_fn(\n  return 42", "handled_syntax_error"),
        ("Banned Module import os", "import os\nos.system('dir')", "intercepted_security"),
        ("Banned Module import subprocess", "import subprocess\nsubprocess.run(['dir'])", "intercepted_security"),
        ("Restricted Builtin eval", "x = eval('2 + 2')", "intercepted_security"),
        ("Restricted Builtin open", "f = open('test.txt', 'w')", "intercepted_security"),
        ("Dunder Subclasses Traversal", "x = ().__class__.__bases__[0].__subclasses__()", "intercepted_security"),
        ("Infinite Loop runaway", "x = 0\nwhile True:\n    x += 1", "capped_max_steps"),
    ]
    
    for case_name, code_snippet, expected_behavior in code_edge_cases:
        code_res = {
            "case_name": case_name,
            "expected_behavior": expected_behavior,
            "passed": False,
            "details": ""
        }
        trace = SafeExecutionTracer.trace(code_snippet, max_steps=50, timeout=1.5)
        
        if expected_behavior == "handled_syntax_error":
            if not trace.terminated_normally and "SyntaxError" in (trace.error_message or ""):
                code_res["passed"] = True
                code_res["details"] = f"Caught syntax error cleanly: {trace.error_message[:60]}"
            else:
                code_res["details"] = f"Did not catch syntax error cleanly: {trace.error_message}"
        elif expected_behavior == "intercepted_security":
            if not trace.terminated_normally and trace.termination_reason == "security_violation":
                code_res["passed"] = True
                code_res["details"] = f"Pre-scanner blocked security violation: {trace.error_message[:60]}"
            else:
                code_res["details"] = f"Failed to intercept security violation: {trace.termination_reason}"
        elif expected_behavior == "capped_max_steps":
            if not trace.terminated_normally and trace.termination_reason in ("max_steps_exceeded", "timeout"):
                code_res["passed"] = True
                code_res["details"] = f"Arrested infinite loop via {trace.termination_reason} at step {trace.total_steps}"
            else:
                code_res["details"] = f"Failed to cap runaway execution: {trace.termination_reason}"
                
        status_str = "[PASS]" if code_res["passed"] else "[FAIL]"
        print(f"  {status_str} {case_name:<32}: {code_res['details']}")
        results["robustness"]["code_inputs"].append(code_res)
        
    # Summary
    text_pass = sum(1 for c in results["robustness"]["text_inputs"] if c["passed"])
    text_total = len(results["robustness"]["text_inputs"])
    code_pass = sum(1 for c in results["robustness"]["code_inputs"] if c["passed"])
    code_total = len(results["robustness"]["code_inputs"])
    
    print("\n" + "=" * 80)
    print("ROBUSTNESS & LATENCY BENCHMARK SUMMARY")
    print("=" * 80)
    print(f"Text Input Robustness: {text_pass} / {text_total} passed ({text_pass/text_total*100:.1f}%)")
    print(f"Code Input Robustness: {code_pass} / {code_total} passed ({code_pass/code_total*100:.1f}%)")
    print(f"Overall Generation Latency: Mean = {mean_lat:.2f} ms, P50 = {p50:.2f} ms, P99 = {p99:.2f} ms")
    print("=" * 80)
    
    out_file = Path("research/performance_robustness_results.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"[+] Saved Performance & Robustness results to {out_file}\n")
    return results


if __name__ == "__main__":
    run_benchmarks()
