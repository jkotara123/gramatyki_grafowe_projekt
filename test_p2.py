import pytest
from test_common import VERT_POS, T0, T1
from common import TriMesh
from p2 import P2


def _make_valid_p2_graph(br_on_t0=True) -> TriMesh:
    """Refinement edge (bond 0) of the source, marked BR, glued to bond 1 of
    the neighbour, whose refinement edge is bond 0."""
    g = TriMesh()
    g.add_tri(T0, VERT_POS)
    g.add_tri(T1, VERT_POS)
    src, dst = (T0, T1) if br_on_t0 else (T1, T0)
    g.glue_tris(src, 0, dst, 1)
    g.nodes[src]["bonds"][0].break_edge = True
    return g


def _state(g):
    return {
        t: (data["refine"], [vars(b).copy() for b in data["bonds"]])
        for t, data in g.nodes(data=True)
    }


def test_p2_iff_valid_lhs():
    g = _make_valid_p2_graph()
    assert P2(g, [T0, T1]).iff() is True
    assert P2(g, [T1, T0]).iff() is True


def test_p2_iff_valid_on_the_other_bond():
    g = _make_valid_p2_graph()
    g.nodes[T1]["bonds"][2].refine_edge = True
    g.nodes[T1]["bonds"][0].refine_edge = False

    assert P2(g, [T0, T1]).iff() is True
    assert P2(g, [T1, T0]).iff() is True

    p = P2(g, [T0, T1])
    assert p.apply() is True

    assert [b.break_edge for b in g.nodes[T0]["bonds"]] == [True, False, False]
    assert [b.break_edge for b in g.nodes[T1]["bonds"]] == [False, False, True]
    assert g.peak_opposite(T1).break_edge
    assert not g.nodes[T0]["refine"] and not g.nodes[T1]["refine"]
    g.assert_tri(T0)
    g.assert_tri(T1)


def test_p2_iff_does_not_modify_graph():
    g = _make_valid_p2_graph()
    before = _state(g)
    assert P2(g, [T0, T1]).iff() is True
    assert _state(g) == before


@pytest.mark.parametrize("br_on_t0", [True, False])
@pytest.mark.parametrize("order", [(T0, T1), (T1, T0)])
def test_p2_apply(br_on_t0, order):
    g = _make_valid_p2_graph(br_on_t0)
    src, dst = (T0, T1) if br_on_t0 else (T1, T0)
    p = P2(g, list(order))
    assert p.apply() is True
    assert [b.break_edge for b in g.nodes[src]["bonds"]] == [True, False, False]
    assert [b.break_edge for b in g.nodes[dst]["bonds"]] == [True, False, False]
    assert g.peak_opposite(dst).break_edge
    assert not g.nodes[T0]["refine"] and not g.nodes[T1]["refine"]
    g.assert_tri(T0)
    g.assert_tri(T1)


def test_p2_not_applicable_twice():
    g = _make_valid_p2_graph()
    p = P2(g, [T0, T1])
    assert p.apply() is True
    assert p.iff() is False
    assert p.apply() is False


def test_p2_rejects_refine_to_refine():
    g = TriMesh()
    g.add_tri(T0, VERT_POS)
    g.add_tri(T1, VERT_POS)
    g.glue_tris(T0, 0, T1, 0)
    g.nodes[T0]["bonds"][0].break_edge = True
    before = _state(g)
    assert P2(g, [T0, T1]).iff() is False
    assert P2(g, [T0, T1]).apply() is False
    assert _state(g) == before


def test_p2_rejects_unmarked_shared_edge():
    g = _make_valid_p2_graph()
    g.nodes[T0]["bonds"][0].break_edge = False
    assert P2(g, [T0, T1]).iff() is False


@pytest.mark.parametrize("b", [0, 2])
def test_p2_rejects_already_marked_neighbour(b):
    g = _make_valid_p2_graph()
    g.nodes[T1]["bonds"][b].break_edge = True
    before = _state(g)
    assert P2(g, [T0, T1]).iff() is False
    assert P2(g, [T0, T1]).apply() is False
    assert _state(g) == before


def test_p2_rejects_not_adjacent():
    g = TriMesh()
    g.add_tri(T0, VERT_POS)
    g.add_tri(T1, VERT_POS)
    g.nodes[T0]["bonds"][0].break_edge = True
    assert P2(g, [T0, T1]).iff() is False


@pytest.mark.parametrize("ts", [[], [T0], [T0, T0], [T0, "missing"], [T0, T1, T0]])
def test_p2_invalid_selection(ts):
    g = _make_valid_p2_graph()
    assert P2(g, ts).iff() is False


def test_p2_in_larger_graph():
    T2 = "T2"
    T3 = "T3"
    T4 = "T4"

    vert_pos = [(-1, -1), (0, +1), (+1, -1)]
    g = TriMesh()
    g.add_tri(T0, vert_pos)
    g.add_tri(T1, vert_pos)
    g.add_tri(T2, vert_pos)
    g.add_tri(T3, vert_pos)
    g.add_tri(T4, vert_pos)
    src, dst = (T0, T1)
    g.glue_tris(src, 2, dst, 1)
    g.nodes[src]["bonds"][2].break_edge = True
    g.nodes[src]["bonds"][0].refine_edge = False
    g.nodes[src]["bonds"][2].refine_edge = True

    g.glue_tris(T0, 1, T2, 0)
    g.glue_tris(T1, 2, T2, 1)

    g.glue_tris(T0, 0, T4, 0)
    g.glue_tris(T1, 0, T4, 1)

    g.glue_tris(T3, 1, T4, 2)

    assert P2(g, [T0, T1]).apply() is True
    assert g.nodes[T1]["bonds"][0].break_edge
    assert not any(b.break_edge for b in g.nodes[T2]["bonds"])
    assert not any(b.break_edge for b in g.nodes[T3]["bonds"])
    assert not any(b.break_edge for b in g.nodes[T4]["bonds"])
