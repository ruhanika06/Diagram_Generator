"""Extract explicitly stated UML messages before the generic entity pipeline."""

import re
from uuid import uuid4

from ir.models import DiagramEdge, DiagramGraph, DiagramNode, DiagramType, NodeShape, NodeStyle, ValidationWarning


MESSAGE = re.compile(
    r"^(?P<sender>.+?)\s+(?P<verb>sends?|returns?|requests?|queries|calls?|"
    r"publishes|notifies|forwards?|issues|delivers?|responds?|verifies|validates|"
    r"checks?|generates|displays|enters|redirects)\b\s*(?P<body>.*)$",
    re.IGNORECASE,
)
RECIPIENT = re.compile(r"\s+(?:to|from|on|with)\s+", re.IGNORECASE)
ARTICLES = re.compile(r"^(?:the|an|a)\s+", re.IGNORECASE)


def extract_sequence(text: str, metadata) -> DiagramGraph:
    participants = {}
    messages = []
    omissions = []
    last_sender = None
    last_caller = {}
    guard = None

    def participant(name):
        name = ARTICLES.sub("", name.strip(" ,:"))
        key = name.casefold()
        if key not in participants:
            matches = [existing for existing in participants if existing.endswith(" " + key)]
            if len(matches) == 1:
                return participants[matches[0]]
            participants[key] = DiagramNode(
                id=f"participant_{len(participants)+1}",
                label=name[0].upper() + name[1:],
                type="participant", style=NodeStyle(shape=NodeShape.LIFELINE),
            )
        return participants[key]

    for sentence in re.split(r"(?<=[.!?;])\s+|\n+", text):
        sentence = sentence.strip(" .;!?")
        if not sentence:
            continue
        if sentence.lower().startswith(("if ", "otherwise,")) and "," in sentence:
            guard, sentence = (part.strip() for part in sentence.split(",", 1))
        for clause in re.split(r"\s+and\s+(?=(?:(?:the|a|an)\s+[^,]+?\s+)?(?:returns?|sends?|requests?|redirects|displays)\b)", sentence, flags=re.I):
            match = MESSAGE.match(clause)
            if not match and last_sender:
                match = MESSAGE.match(f"{last_sender.label} {clause}")
            if not match:
                omissions.append(clause)
                continue
            actor, verb, body = match.group("sender", "verb", "body")
            if not ARTICLES.sub("", actor.strip()):
                omissions.append(clause)
                continue
            sender = last_sender if actor.casefold() in {"it", "they"} and last_sender else participant(actor)
            target = sender
            parts = RECIPIENT.split(body, maxsplit=1)
            message_type = "synchronous"
            if verb.lower().startswith(("return", "respond")):
                message_type = "return"
            elif verb.lower().startswith(("publish", "notif")):
                message_type = "asynchronous"
            if len(parts) == 2 and parts[1].strip():
                target_name = parts[1]
                if verb.lower() == "redirects":
                    target_name = parts[0]
                if target_name.strip() and ARTICLES.sub("", target_name.strip()):
                    target = participant(target_name)
            elif verb.lower().startswith(("quer", "call")) and body.strip():
                target = participant(body)
            elif message_type == "return":
                target = last_caller.get(sender.id)
                if target is None:
                    omissions.append(clause)
                    continue
            elif verb.lower().startswith(("send", "request", "forward", "deliver", "publish")):
                omissions.append(clause)
                continue
            if target.id != sender.id and message_type != "return":
                last_caller[target.id] = sender
            messages.append(DiagramEdge(
                id=f"message_{len(messages)+1}", source=sender.id, target=target.id,
                edge_type=message_type, label=f"{verb.capitalize()} {parts[0]}".strip(),
                sequence_order=len(messages)+1, metadata={"guard": guard} if guard else {},
            ))
            last_sender = sender

    if not messages:
        raise ValueError("No sequence messages were resolved. Describe who sends what to whom.")
    used = {endpoint for message in messages for endpoint in (message.source, message.target)}
    warnings = []
    if omissions:
        warnings.append(ValidationWarning(
            code="W_UNRESOLVED_MESSAGES",
            message=f"{len(omissions)} interaction clause(s) could not be mapped to explicit messages.",
        ))
    return DiagramGraph(
        id=str(uuid4()), diagram_type=DiagramType.SEQUENCE_DIAGRAM, metadata=metadata,
        nodes=[node for node in participants.values() if node.id in used], edges=messages, warnings=warnings,
    )
