from copy import deepcopy

import pytest
from common import TriMesh
from p1 import P1

T0 = "T0"
VERT_POS = [(0, 0), (2, 0), (0, 2)]


def make_graph(re=0):
    g = TriMesh()
    g.add_tri(T0, list(VERT_POS))
    g.nodes[T0]["refine"] = True
    for b in g.nodes[T0]["bonds"]:
        b.refine_edge = b.b == re
        b.boundary = True
    return g


def snapshot(g):
    nodes = {
        t: {**data, "bonds": [vars(b).copy() for b in data["bonds"]]}
        for t, data in g.nodes(data=True)
    }
    edges = {(u, v): data for u, v, data in g.edges(data=True)}
    return deepcopy((nodes, edges, g.graph, g.compat_stack))


@pytest.mark.parametrize("re", [0, 1, 2])
def test_p1_apply(re):
    g = make_graph(re)
    before = snapshot(g)
    expected = deepcopy(before)
    expected[0][T0]["bonds"][re]["break_edge"] = True
    p = P1(g, [T0])
    assert p.iff() is True
    assert snapshot(g) == before
    assert p.apply() is True
    assert snapshot(g) == expected


# Odrzucenie P1 przy niepoprawnych atrybutach lub strukturze
@pytest.mark.parametrize("invalid", [
    "R=0", "BR on RE", "BR on other", "no RE", "two RE",
    "two bonds", "four bonds", "self loop",
])
def test_p1_rejects(invalid):
    g = make_graph()
    data = g.nodes[T0]
    bonds = data["bonds"]
    if invalid == "R=0":
        data["refine"] = False
    elif invalid == "BR on RE":
        bonds[0].break_edge = True
    elif invalid == "BR on other":
        bonds[1].break_edge = True
    elif invalid == "no RE":
        bonds[0].refine_edge = False
    elif invalid == "two RE":
        bonds[1].refine_edge = True
    elif invalid == "two bonds":
        bonds.pop()
    elif invalid == "four bonds":
        from common import Bond
        bonds.append(Bond(3))
    elif invalid == "self loop":
        g.add_edge(T0, T0, from_bond=0, to_bond=1)
    before = snapshot(g)
    p = P1(g, [T0])
    assert p.iff() is False
    assert p.apply() is False
    assert snapshot(g) == before


# Niepoprawny wybór wierzchołków: brak, nadmiar lub brak w grafie
@pytest.mark.parametrize("ts", [[], [T0, "T1"], ["missing"]])
def test_p1_invalid_selection(ts):
    g = make_graph()
    g.add_tri("T1", [(2, 0), (0, 0), (1, -2)])
    before = snapshot(g)
    p = P1(g, ts)
    assert p.iff() is False
    assert p.apply() is False
    assert snapshot(g) == before


# Zachowanie osadzenia produkcji w większym grafie
def test_p1_in_larger_graph():
    g = make_graph()
    neighbors = [
        [(2, 0), (0, 0), (1, -2)],
        [(0, 2), (2, 0), (2, 2)],
        [(0, 0), (0, 2), (-2, 1)],
    ]
    for i, verts in enumerate(neighbors):
        t = f"T{i + 1}"
        g.add_tri(t, verts)
        for b in g.nodes[t]["bonds"]:
            b.boundary = True
        g.glue_tris(T0, i, t, 0)
        g.nodes[T0]["bonds"][i].boundary = False
        g.nodes[t]["bonds"][0].boundary = False
    g.nodes["T1"]["refine"] = True
    expected = snapshot(g)
    expected[0][T0]["bonds"][0]["break_edge"] = True
    p = P1(g, [T0])
    assert p.iff() is True
    assert p.apply() is True
    assert snapshot(g) == expected


# Odrzucenie ponownego zastosowania P1 do tego samego elementu
def test_p1_repeated():
    g = make_graph()
    p = P1(g, [T0])
    assert p.apply() is True
    before = snapshot(g)
    assert p.iff() is False
    assert p.apply() is False
    assert snapshot(g) == before
