"""Extract explicit module prerequisites as directed dependency edges."""

import re

from ir.models import DiagramEdge, DiagramGraph, DiagramNode, DiagramType
from ir.validators import GraphTopologicalAnalyzer


DEPENDENCY = re.compile(r"^(.+?)\s+(?:depends? on|requires?)\s+(.+)$", re.I)


def extract_dependencies(text, metadata):
    nodes = {}
    edges = {}

    def identify(phrase):
        label = re.sub(r"^(?:the|a|an)\s+", "", phrase.strip(), flags=re.I)
        label = re.sub(r"\s+modules?$", "", label, flags=re.I)
        key = label.casefold()
        if key not in nodes:
            nodes[key] = DiagramNode(
                id=f"module_{len(nodes)+1}", label=label, type="task",
            )
        return nodes[key].id

    sentences = [sentence.strip(" .;") for sentence in re.split(r"[.;]\s+", text) if sentence.strip(" .;")]
    clauses = [DEPENDENCY.fullmatch(sentence) for sentence in sentences]
    if not clauses or not all(clauses):
        return None
    for clause in clauses:
        source = identify(clause[1])
        for phrase in re.split(r",\s*(?:and\s+)?|\s+and\s+", clause[2], flags=re.I):
            if not phrase.strip():
                continue
            target = identify(phrase)
            if (source, target) not in edges:
                edges[source, target] = DiagramEdge(
                    id=f"dependency_{len(edges)+1}", source=source, target=target,
                    label="depends on", edge_type="depends_on",
                )
    if not edges:
        return None
    cycles = GraphTopologicalAnalyzer.find_cycles({node.id for node in nodes.values()}, list(edges.values()))
    for cycle in cycles:
        for source, target in zip(cycle, cycle[1:]):
            edges[source, target].metadata["cycle"] = True
    return DiagramGraph(diagram_type=DiagramType.DEPENDENCY_GRAPH, metadata=metadata,
                        nodes=list(nodes.values()), edges=list(edges.values()))
