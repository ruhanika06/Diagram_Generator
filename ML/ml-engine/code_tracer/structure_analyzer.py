"""Build source-mapped structure diagrams without executing user code."""

from typing import get_args

from tree_sitter_language_pack import SupportedLanguage, get_parser

from ir.models import DiagramGraph, ValidationWarning
from nlp.code_interface import CodeDiagramBridge, CodeGraphInput


GRAMMAR_LANGUAGES = frozenset(get_args(SupportedLanguage))
LANGUAGE_ALIASES = {
    "c++": "cpp", "c#": "csharp", "golang": "go",
    "js": "javascript", "ts": "typescript",
}
LANGUAGE_NAMES = {
    "c": "C", "cpp": "C++", "csharp": "C#", "go": "Go",
    "javascript": "JavaScript", "typescript": "TypeScript",
    "tsx": "TypeScript (TSX)", "kotlin": "Kotlin", "php": "PHP",
    "rust": "Rust", "sql": "SQL", "objectivec": "Objective-C",
}
NODE_LIMIT = 120

CONTROL_TYPES = {
    "if_expression", "if_statement", "else_clause", "switch_expression",
    "switch_statement", "match_expression", "match_statement", "match_arm",
    "when_expression", "conditional_expression", "case_statement", "case_clause",
}
LOOP_TYPES = {
    "for_expression", "for_statement", "for_in_statement", "for_range_loop",
    "foreach_statement", "enhanced_for_statement", "while_expression",
    "while_statement", "do_statement", "do_while_statement", "loop_expression",
}


def normalize_language(language: str) -> str:
    name = language.strip().lower()
    return LANGUAGE_ALIASES.get(name, name)


def diagram_node_type(syntax_type: str) -> str | None:
    if syntax_type in CONTROL_TYPES:
        return "condition"
    if syntax_type in LOOP_TYPES:
        return "loop"
    if syntax_type.startswith("return_") or syntax_type == "return":
        return "return"
    if syntax_type in {"call", "call_expression", "method_invocation", "function_call_expression", "invocation_expression"}:
        return "function_call"
    if "function" in syntax_type or "method" in syntax_type:
        if syntax_type.endswith(("_definition", "_declaration", "_item")):
            return "function_def"
    if syntax_type.endswith(("_statement", "_declaration", "_definition", "_directive", "_item")):
        if syntax_type not in {"compound_statement", "block_statement", "expression_statement", "empty_statement"}:
            return "statement"
    if syntax_type in {"assignment", "assignment_expression", "short_var_declaration"}:
        return "statement"
    return None


def structure_diagram(source: str, language: str) -> DiagramGraph:
    if not source.strip():
        raise ValueError("Enter a non-empty code snippet.")

    lines = source.splitlines()
    data = CodeGraphInput(source_code=source, language=language)
    data.entities.append({"id": "source", "label": "Source snippet", "type": "statement"})

    def add_node(parent, start, end, snippet, kind, syntax_type=None):
        node_id = f"source_{len(data.entities)}"
        data.entities.append({
            "id": node_id,
            "label": snippet,
            "type": kind,
            "line_start": start,
            "line_end": end,
            "code_snippet": snippet,
            "attributes": {"syntax_type": syntax_type} if syntax_type else {},
        })
        data.relations.append({
            "source": parent,
            "target": node_id,
            "edge_type": "contains" if syntax_type or parent == "source" else "source_order",
        })
        return node_id

    warnings = []
    truncated = False
    if language != "other":
        source_bytes = source.encode("utf-8")
        root = get_parser(language).parse(source_bytes).root_node
        if root.has_error:
            warnings.append(("W_PARTIAL_PARSE", "The snippet contains incomplete or unrecognized syntax. The diagram shows the structure the parser could recover."))
        pending = [(node, "source", True) for node in reversed(root.named_children)]
        while pending:
            node, parent, top_level = pending.pop()
            syntax_type = node.type
            kind = diagram_node_type(syntax_type)
            if kind or (top_level and syntax_type not in {"comment", "ERROR"}):
                if len(data.entities) >= NODE_LIMIT:
                    truncated = True
                    break
                start_row, _ = node.start_point
                end_row, end_column = node.end_point
                snippet = source_bytes[node.start_byte:node.end_byte].decode("utf-8").partition("\n")[0].strip()
                if snippet:
                    parent = add_node(
                        parent, start_row + 1, max(start_row + 1, end_row + bool(end_column)),
                        snippet[:120], kind or "statement", syntax_type,
                    )
            pending.extend((child, parent, False) for child in reversed(node.named_children))

    if len(data.entities) == 1:
        warnings.append(("W_SOURCE_ORDER", "This diagram follows source line order. It does not infer control flow."))
        parent = "source"
        for number, line in enumerate(lines, 1):
            if not line.strip():
                continue
            if len(data.entities) >= NODE_LIMIT:
                truncated = True
                break
            parent = add_node(parent, number, number, line.strip()[:120], "statement")

    if truncated:
        warnings.append(("W_STRUCTURE_LIMIT", f"The diagram is limited to {NODE_LIMIT} nodes. Use a smaller snippet to see the remaining structure."))

    graph = CodeDiagramBridge.build_code_diagram(data)
    graph.metadata.title = "Code structure" if language != "other" and not any(code == "W_SOURCE_ORDER" for code, _ in warnings) else "Source order"
    graph.warnings.extend(ValidationWarning(code=code, message=message) for code, message in warnings)
    return graph

CODE_EXPLANATIONS = {
    "condition": "This decision checks a condition and selects which branch to follow.",
    "loop": "This loop can repeat its body while its condition or iteration rule allows.",
    "return": "This statement exits the current function, optionally returning a value.",
    "function_def": "This declares a function. Its body is available to run when called.",
    "function_call": "This invokes a function or method with the supplied arguments.",
}


def source_step(graph: DiagramGraph, line_number: int, line: str) -> tuple[str, str]:
    """Describe the most specific parsed construct covering a source line."""
    if not line.strip():
        return "blank", "This line is blank and separates sections of the snippet."
    candidates = [
        node for node in graph.nodes
        if (loc := node.source_location) and loc.line_start <= line_number <= loc.line_end
    ]
    node = min(
        candidates,
        key=lambda node: (
            node.source_location.line_start != line_number,
            node.source_location.line_end - node.source_location.line_start,
            node.type not in CODE_EXPLANATIONS,
        ),
        default=None,
    )
    if node is None or node.source_location.line_start != line_number:
        return "source_line", f"Source line {line_number}: {line.strip()[:160]}"
    if node.type in CODE_EXPLANATIONS:
        return node.type, f"{CODE_EXPLANATIONS[node.type]} {line.strip()[:160]}"
    syntax_type = node.attributes.get("syntax_type")
    if syntax_type:
        return node.type, f"This line begins a {syntax_type.replace('_', ' ')}: {line.strip()[:160]}"
    return "source_line", f"Source line {line_number}: {line.strip()[:160]}"
