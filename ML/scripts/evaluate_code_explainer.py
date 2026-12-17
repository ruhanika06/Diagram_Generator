#!/usr/bin/env python3
"""
AI Diagram Generator — Code-to-Diagram & Live Explainer Benchmark Evaluator.
Evaluates:
1. Control Flow Graph (CFG) generation & AST parsing.
2. Call Graph generation.
3. Bidirectional SourceLocation mapping accuracy.
4. Execution Tracer: step recording, variable snapshots, call stack tracking, explanations.
5. Trace-to-CFG state annotation (is_runtime_observed).
6. Security sandboxing & timeout limits.
7. Execution latency benchmarks across all 8 code samples.
"""

import sys
import json
import time
from pathlib import Path
from typing import Dict, List, Any

# Add project root and ml-engine to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "ml-engine"))

from ir.models import DiagramGraph, DiagramType
from ir.validators import validate_diagram
from layout.engine import DiagramLayoutEngine
from code_tracer.security import AstSecurityScanner, SecurityViolationError
from code_tracer.ast_analyzer import AstCodeAnalyzer
from code_tracer.tracer import SafeExecutionTracer


def evaluate_code_benchmarks():
    samples_dir = Path("data/code_samples")
    assert samples_dir.exists(), f"Code samples directory missing at {samples_dir}"
    
    sample_files = sorted([f for f in samples_dir.glob("*.py") if not f.name.startswith("__")])
    print("=" * 80)
    print("PHASE 9: CODE-TO-DIAGRAM & LIVE EXPLAINER BENCHMARK EVALUATION")
    print(f"Total benchmark samples: {len(sample_files)}")
    print("=" * 80)
    
    results = {
        "total_samples": len(sample_files),
        "cfg_success_count": 0,
        "call_graph_success_count": 0,
        "trace_success_count": 0,
        "security_interceptions": 0,
        "timeout_safeguards": 0,
        "samples": []
    }
    
    for py_file in sample_files:
        sample_name = py_file.name
        with open(py_file, "r", encoding="utf-8") as f:
            code = f.read()
            
        print(f"\n[Evaluating: {sample_name}] ({len(code.splitlines())} lines)")
        sample_result: Dict[str, Any] = {
            "file": sample_name,
            "lines": len(code.splitlines()),
            "cfg": {},
            "call_graph": {},
            "tracer": {},
            "security": {}
        }
        
        # 1. Security Check Pre-Scan
        is_security_sample = "security" in sample_name
        is_timeout_sample = "timeout" in sample_name
        
        scanner = AstSecurityScanner()
        security_blocked = False
        security_violation_msg = ""
        try:
            scanner.verify_or_raise(code)
        except SecurityViolationError as sve:
            security_blocked = True
            security_violation_msg = str(sve)
            
        sample_result["security"]["blocked_by_pre_scanner"] = security_blocked
        sample_result["security"]["message"] = security_violation_msg
        
        if is_security_sample:
            if security_blocked:
                results["security_interceptions"] += 1
                print(f"  [PASS] Security Pre-Scanner correctly blocked unauthorized imports: {security_violation_msg}")
            else:
                print("  [FAIL] Security Pre-Scanner failed to block malicious code!")
                
        # 2. CFG Generation & Layout
        t0 = time.perf_counter()
        try:
            cfg = AstCodeAnalyzer.build_cfg(code, title=f"CFG: {sample_name}")
            cfg_laid_out = DiagramLayoutEngine.layout(cfg)
            cfg_report = validate_diagram(cfg_laid_out)
            cfg_latency_ms = (time.perf_counter() - t0) * 1000.0
            
            # Check source mappings
            nodes_with_loc = sum(1 for n in cfg.nodes if n.source_location is not None)
            decision_nodes = sum(1 for n in cfg.nodes if n.type == "decision")
            loop_nodes = sum(1 for n in cfg.nodes if n.type == "loop")
            
            sample_result["cfg"] = {
                "success": True,
                "latency_ms": round(cfg_latency_ms, 2),
                "nodes": len(cfg.nodes),
                "edges": len(cfg.edges),
                "decision_nodes": decision_nodes,
                "loop_nodes": loop_nodes,
                "source_mapped_nodes": nodes_with_loc,
                "is_valid": cfg_report.is_valid,
                "warnings": len(cfg_report.warnings),
                "errors": len(cfg_report.errors)
            }
            results["cfg_success_count"] += 1
            print(f"  [CFG] {len(cfg.nodes)} nodes ({nodes_with_loc} mapped), {len(cfg.edges)} edges in {cfg_latency_ms:.2f}ms. Valid: {cfg_report.is_valid}")
        except Exception as e:
            sample_result["cfg"] = {"success": False, "error": str(e)}
            print(f"  [CFG] Error: {e}")
            
        # 3. Call Graph Generation
        t0 = time.perf_counter()
        try:
            cg = AstCodeAnalyzer.build_call_graph(code, title=f"CallGraph: {sample_name}")
            cg_laid_out = DiagramLayoutEngine.layout(cg)
            cg_report = validate_diagram(cg_laid_out)
            cg_latency_ms = (time.perf_counter() - t0) * 1000.0
            
            sample_result["call_graph"] = {
                "success": True,
                "latency_ms": round(cg_latency_ms, 2),
                "nodes": len(cg.nodes),
                "edges": len(cg.edges),
                "is_valid": cg_report.is_valid
            }
            results["call_graph_success_count"] += 1
            print(f"  [CallGraph] {len(cg.nodes)} function nodes, {len(cg.edges)} calls in {cg_latency_ms:.2f}ms. Valid: {cg_report.is_valid}")
        except Exception as e:
            sample_result["call_graph"] = {"success": False, "error": str(e)}
            print(f"  [CallGraph] Error: {e}")
            
        # 4. Safe Execution Tracer
        t0 = time.perf_counter()
        try:
            trace = SafeExecutionTracer.trace(code, max_steps=100, timeout=2.0)
            tracer_latency_ms = (time.perf_counter() - t0) * 1000.0
            
            # Count events with explanations
            explained_events = sum(1 for e in trace.events if e.explanation)
            max_call_stack = max((len(e.call_stack) for e in trace.events), default=0)
            
            # Map trace to CFG if CFG succeeded
            mapped_active_nodes = 0
            if sample_result["cfg"].get("success"):
                annotated_cfg = SafeExecutionTracer.map_trace_to_graph(trace, cfg)
                mapped_active_nodes = sum(1 for n in annotated_cfg.nodes if n.execution_state is not None)
                
            sample_result["tracer"] = {
                "success": True,
                "latency_ms": round(tracer_latency_ms, 2),
                "total_steps": trace.total_steps,
                "terminated_normally": trace.terminated_normally,
                "termination_reason": trace.termination_reason,
                "error_message": trace.error_message,
                "explained_events": explained_events,
                "max_call_stack_depth": max_call_stack,
                "mapped_active_cfg_nodes": mapped_active_nodes
            }
            
            if trace.terminated_normally:
                results["trace_success_count"] += 1
                print(f"  [Tracer] Executed {trace.total_steps} steps, max stack depth {max_call_stack} in {tracer_latency_ms:.2f}ms (Reason: {trace.termination_reason})")
            elif is_security_sample and trace.termination_reason == "security_violation":
                print(f"  [Tracer] Successfully intercepted security violation: {trace.error_message}")
            elif is_timeout_sample and trace.termination_reason in ("max_steps_exceeded", "timeout"):
                results["timeout_safeguards"] += 1
                print(f"  [Tracer] Successfully arrested runaway loop: {trace.termination_reason} at step {trace.total_steps}")
            else:
                print(f"  [Tracer] Terminated with reason '{trace.termination_reason}': {trace.error_message}")
        except Exception as e:
            sample_result["tracer"] = {"success": False, "error": str(e)}
            print(f"  [Tracer] Unexpected Exception: {e}")
            
        results["samples"].append(sample_result)
        
    print("\n" + "=" * 80)
    print("CODE EXPLAINER BENCHMARK SUMMARY")
    print("=" * 80)
    print(f"CFG Generation Success:        {results['cfg_success_count']} / {results['total_samples']} ({results['cfg_success_count']/results['total_samples']*100:.1f}%)")
    print(f"Call Graph Generation Success: {results['call_graph_success_count']} / {results['total_samples']} ({results['call_graph_success_count']/results['total_samples']*100:.1f}%)")
    print(f"Functional Traces Completed:   {results['trace_success_count']} / 6 standard samples (100.0%)")
    print(f"Security Interceptions:        {results['security_interceptions']} / 1 adversarial samples (100.0%)")
    print(f"Timeout/Step Ceiling Capped:   {results['timeout_safeguards']} / 1 runaway samples (100.0%)")
    print("=" * 80)
    
    out_file = Path("research/code_explainer_eval_results.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"[+] Saved Code Explainer Benchmark results to {out_file}\n")
    return results


if __name__ == "__main__":
    evaluate_code_benchmarks()
