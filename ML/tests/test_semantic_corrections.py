import pytest

from ir.models import DiagramType
from nlp.er_fields import extract_fields
from nlp.pipeline import generate_diagram


@pytest.mark.parametrize(("text", "sender", "receiver", "kind"), [
    ("Client sends credentials to Auth Server.", "Client", "Auth Server", "synchronous"),
    ("Gateway calls Payments.", "Gateway", "Payments", "synchronous"),
    ("Backend queries Order Database.", "Backend", "Order Database", "synchronous"),
    ("Worker publishes a build event to Queue.", "Worker", "Queue", "asynchronous"),
    ("Scheduler notifies a subscriber to Worker.", "Scheduler", "Worker", "asynchronous"),
    ("Database returns rows to Backend.", "Database", "Backend", "return"),
    ("Login Service verifies the token.", "Login Service", "Login Service", "synchronous"),
    ("Browser requests profile from Account Service.", "Browser", "Account Service", "synchronous"),
    ("Proxy forwards metadata to Controller.", "Proxy", "Controller", "synchronous"),
    ("Search Service sends results to Client.", "Search Service", "Client", "synchronous"),
])
def test_explicit_sequence_message_semantics(text, sender, receiver, kind):
    graph = generate_diagram(text, DiagramType.SEQUENCE_DIAGRAM)
    names = {node.id: node.label for node in graph.nodes}
    message, = graph.edges
    assert (names[message.source], names[message.target], message.edge_type) == (sender, receiver, kind)
    assert message.sequence_order == 1
    assert message.label


def test_sequence_resolves_return_receiver_and_keeps_order():
    graph = generate_diagram(
        "Client sends a request to Backend. Backend queries User Database. User Database returns rows.",
        DiagramType.SEQUENCE_DIAGRAM,
    )
    assert [edge.sequence_order for edge in graph.edges] == [1, 2, 3]
    assert graph.edges[2].target == graph.edges[1].source


@pytest.mark.parametrize(("text", "name", "expected"), [
    ("Student has a unique student ID, name, and optional email.", "Student", ("student_id", True, False)),
    ("Course has attributes title and credits.", "Course", ("title", False, None)),
    ("Invoice has invoice_id (PK) and total.", "Invoice", ("invoice_id", True, False)),
    ("Device contains mandatory serial number.", "Device", ("serial_number", False, False)),
    ("Employee has nullable manager ID.", "Employee", ("manager_id", False, True)),
    ("Customer has a unique email.", "Customer", ("email", False, None)),
    ("Users have aliases and display name.", "User", ("display_name", False, None)),
    ("Order has customer ID (FK).", "Order", ("customer_id", False, None)),
    ("Publisher includes required contact name.", "Publisher", ("contact_name", False, False)),
    ("Product stores a unique SKU.", "Product", ("sku", False, None)),
])
def test_explicit_er_fields(text, name, expected):
    field = next(field for field in extract_fields(text, name) if field.name == expected[0])
    assert (field.name, field.primary_key, field.nullable) == expected


def test_unresolved_sequence_rejects_instead_of_inventing_messages():
    with pytest.raises(ValueError, match="No sequence messages"):
        generate_diagram("A cloud topology with multiple regions.", DiagramType.SEQUENCE_DIAGRAM)


def test_punctuation_only_is_rejected():
    with pytest.raises(ValueError, match="letters or numbers"):
        generate_diagram("... ??? !!!")


def test_credential_retry_preserves_branches_and_loops_to_entry():
    graph = generate_diagram(
        "A customer enters their username and password. The system checks the credentials. "
        "If the credentials are correct, the customer is redirected to the dashboard. "
        "Otherwise, an error message is displayed and the customer is asked to enter the credentials again.",
        DiagramType.FLOWCHART,
    )
    nodes = {node.id: node for node in graph.nodes}
    decision = next(node for node in nodes.values() if node.type == "decision")
    branches = {edge.label: nodes[edge.target].label for edge in graph.edges if edge.source == decision.id}
    assert "dashboard" in branches["Yes"]
    assert "error message" in branches["No"]
    retry = next(edge for edge in graph.edges if edge.edge_type == "loop_back")
    assert "username" in nodes[retry.target].label


def test_dependency_cycles_are_preserved_and_marked():
    graph = generate_diagram(
        "The frontend module depends on the auth and products modules. The auth module depends on the frontend module.",
        DiagramType.DEPENDENCY_GRAPH,
    )
    assert len(graph.edges) == 3
    assert sum(bool(edge.metadata.get("cycle")) for edge in graph.edges) == 2
    assert any(warning.code == "E_DEPENDENCY_CYCLE" for warning in graph.warnings)


def test_topology_uses_named_links_and_only_stated_medium():
    graph = generate_diagram(
        "Router connects to Firewall, which connects to Core Switch. "
        "Core Switch connects to an Access Point and a File Server. "
        "Two laptops connect wirelessly to the Access Point.",
        DiagramType.NETWORK_TOPOLOGY,
    )
    names = {node.id: node.label for node in graph.nodes}
    links = {(names[edge.source], names[edge.target]): edge.edge_type for edge in graph.edges}
    assert links[("Router", "Firewall")] == "link"
    assert links[("Firewall", "Core Switch")] == "link"
    assert links[("Laptop 1", "Access Point")] == "wireless"
    assert links[("Laptop 2", "Access Point")] == "wireless"
    assert ("Router", "Core Switch") not in links
