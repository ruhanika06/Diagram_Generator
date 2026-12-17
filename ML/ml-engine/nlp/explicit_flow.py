"""Extract explicit if/otherwise workflows without treating actors as steps."""

import re

from ir.models import DiagramEdge, DiagramGraph, DiagramNode, DiagramType, NodeShape, NodeStyle, ValidationWarning


BRANCHES = re.compile(
    r"\bif\s+(?P<condition>[^,.;]+?)(?:,\s*|\s+then\s+)"
    r"(?P<yes>.+?)[.;]?\s+otherwise\b[,]?\s+(?P<no>[^.;]+)",
    re.IGNORECASE,
)
RETRY = re.compile(r"\b(?:retry|try again|repeat|enter .+ again)\b", re.IGNORECASE)


def extract_explicit_flow(text, metadata):
    match = BRANCHES.search(text)
    if not match or re.search(r"\b(?:if|otherwise)\b", text[match.end():], re.I):
        return None
    steps = [part.strip(" .;") for part in re.split(r"[.;]\s+", text[:match.start()]) if part.strip(" .;")]
    if re.search(r"\bif\b", text[:match.start()] + match["yes"] + match["no"], re.I):
        return None

    nodes = []
    edges = []

    def node(label, kind):
        index = len(nodes) + 1
        shape = NodeShape.DIAMOND if kind == "decision" else NodeShape.ROUNDED_RECTANGLE
        nodes.append(DiagramNode(id=f"step_{index}", label=label[0].upper() + label[1:], type=kind, style=NodeStyle(shape=shape)))
        return nodes[-1].id

    def edge(source, target, label=None, kind="flow"):
        edges.append(DiagramEdge(
            id=f"flow_{len(edges)+1}", source=source, target=target, label=label, edge_type=kind,
        ))

    previous = node("Start", "terminal")
    entry = previous
    for index, step in enumerate(steps):
        current = node(step, "process")
        edge(previous, current)
        if index == 0:
            entry = current
        previous = current

    decision = node(match["condition"].strip() + "?", "decision")
    edge(previous, decision)
    yes = node(match["yes"].strip(" .;"), "process")
    no = node(match["no"].strip(" .;"), "process")
    edge(decision, yes, "Yes", "branch_yes")
    edge(decision, no, "No", "branch_no")
    end = node("End", "terminal")
    edge(yes, end)
    if RETRY.search(match["no"]):
        edge(no, entry if steps else decision, "Retry", "loop_back")
    else:
        edge(no, end)
    warnings = []
    if text[match.end():].strip(" .;"):
        warnings.append(ValidationWarning(
            code="W_UNRESOLVED_CONTINUATION",
            message="The continuation after the conditional could not be assigned to a branch.",
        ))
    return DiagramGraph(diagram_type=DiagramType.FLOWCHART, nodes=nodes, edges=edges, metadata=metadata, warnings=warnings)
