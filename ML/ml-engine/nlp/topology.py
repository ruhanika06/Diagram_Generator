"""Build topology links from named endpoints and stated media."""

import re

from ir.models import DiagramEdge, DiagramNode, DiagramType
from .adapters import get_adapter_for_type


LINK = re.compile(
    r"^(.+?)\s+(?:connects?|links?)\s+(?:(wirelessly|via Ethernet|by cable)\s+)?to\s+(.+)$",
    re.I,
)
DEVICE_TYPES = {
    "access point": "access_point", "firewall": "firewall", "switch": "switch",
    "router": "router", "server": "server", "internet": "internet",
    "gateway": "gateway", "cloud": "cloud", "subnet": "subnet",
    "workstation": "workstation", "computer": "workstation", "laptop": "workstation",
}
COUNTS = {"two": 2, "three": 3, "four": 4, "five": 5}


def extract_topology(text, metadata):
    nodes = {}
    edges = {}
    last_target = None

    def devices(phrase):
        label = re.sub(r"^(?:the|a|an)\s+", "", phrase.strip(), flags=re.I)
        if not label:
            return []
        count_match = re.match(r"^(two|three|four|five|[2-9])\s+(.+s)$", label, re.I)
        labels = [label]
        if count_match:
            number, plural = count_match.groups()
            count = int(number) if number.isdigit() else COUNTS[number.lower()]
            labels = [f"{plural[:-1]} {index}" for index in range(1, count + 1)]
        result = []
        for item in labels:
            key = item.casefold()
            aliases = [existing for existing in nodes if existing.endswith(" " + key)]
            if key not in nodes and len(aliases) == 1:
                key = aliases[0]
            if key not in nodes:
                kind = next((value for term, value in DEVICE_TYPES.items() if re.search(rf"\b{term}\b", key)), "device")
                nodes[key] = DiagramNode(id=f"device_{len(nodes)+1}", label=item[0].upper() + item[1:], type=kind)
            result.append(nodes[key])
        return result

    clauses = re.split(r"[.;]\s+|,\s*(?=which\s+(?:connects?|links?)\b)", text, flags=re.I)
    for clause in clauses:
        match = LINK.fullmatch(clause.strip(" .;"))
        if not match:
            return None
        endpoint, medium, target_text = match.groups()
        sources = [last_target] if endpoint.casefold() == "which" and last_target else devices(endpoint)
        targets = []
        for phrase in re.split(r",\s*(?:and\s+)?|\s+and\s+", target_text, flags=re.I):
            targets.extend(devices(phrase))
        last_target = targets[-1] if len(targets) == 1 else None
        kind = "wireless" if medium and medium.lower() == "wirelessly" else "ethernet" if medium else "link"
        for source in sources:
            for target in targets:
                pair = tuple(sorted((source.id, target.id)))
                if source.id == target.id or (pair, kind) in edges:
                    continue
                edges[pair, kind] = DiagramEdge(
                    id=f"link_{len(edges)+1}", source=source.id, target=target.id,
                    edge_type=kind, label={"wireless": "Wireless", "ethernet": medium}.get(kind),
                    directed=False,
                )
    if not edges:
        return None
    return get_adapter_for_type(DiagramType.NETWORK_TOPOLOGY).adapt(
        list(nodes.values()), list(edges.values()), text, metadata,
    )
