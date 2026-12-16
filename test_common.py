import pytest

from common import TriMesh


T0 = "T0" # label
T1 = "T1" # label
VERT_POS = [(-1,-1), (0,+1), (+1,-1)]


def test_cons_one_tri():
	g = TriMesh()
	g.add_tri(T0, VERT_POS)
	assert g.degree[T0] == 0
	assert not g.nodes[T0]["refine"]
	g.assert_tri(T0)
	# TODO: test boundary bonds - maybe as a part of assert_tri()?


def make_two_tris() -> TriMesh:
	g = TriMesh()
	g.add_tri(T0, VERT_POS)
	g.add_tri(T1, VERT_POS)
	return g


def test_gluuuueee():
	g = TriMesh()
	g.add_tri(T0, VERT_POS)
	g.add_tri(T1, VERT_POS)
	g.glue_tris(T0, 0, T1, 0)
	assert not g.nodes[T0]["bonds"][0].boundary
	assert g.nodes[T0]["bonds"][1].boundary
	assert g.nodes[T0]["bonds"][2].boundary
	assert not g.nodes[T1]["bonds"][0].boundary
	assert g.nodes[T1]["bonds"][1].boundary
	assert g.nodes[T1]["bonds"][2].boundary


def test_compat_div_refine_to_refine():
	g = make_two_tris()
	# glue the tris by the refinement edges
	g.glue_tris(T0, 0, T1, 0)
	assert g.compat_divisible(T0)
	assert g.compat_divisible(T1)


def test_compat_div_refine_to_not_refine():
	g = make_two_tris()
	# mark T1/1 (bond 1) as boundary
	# glue the tris by the refinement edge 
	g.glue_tris(T0, 0, T1, 1)
	assert not g.compat_divisible(T0)
	assert g.compat_divisible(T1) # because the RE is boundary


def test_compat_div_refine_and_boundary():
	g = make_two_tris()
	# mark T1/1 (bond 1) as boundary
	assert g.compat_divisible(T0)


def assert_conforming(g):
	for t in g:
		g.assert_tri(t)
		for bond in g.nodes[t]["bonds"]:
			neighbour, index = g.neigh(t, bond.b)
			assert bond.boundary == (neighbour is None)
			if neighbour is not None:
				assert g.neigh(neighbour, index) == (t, bond.b)
				assert set(g.vert_pos(t, bond.b)) == set(g.vert_pos(neighbour, index))


def test_refine_iterative_boundary():
	g = TriMesh()
	g.add_tri(T0, [(0, 0), (2, 0), (0, 2)])
	steps = []
	assert g.refine_iterative(T0, on_step=lambda t, message: steps.append(message))
	assert [step.split(":", 1)[0] for step in steps if step.startswith("P")] == ["P0", "P1", "P4"]
	assert len(g) == 2
	assert (1, 0) in g.nodes[T0]["verts"]
	assert g.refine_iterative(T0)
	assert len(g) == 3
	assert not g.compat_stack
	assert_conforming(g)


@pytest.mark.parametrize("premarked", [False, True])
def test_refine_iterative_retries_after_neighbours_split(premarked):
	g = TriMesh()
	g.add_tri("A", [(0, 2), (2, 0), (2, 2)])
	g.add_tri("B", [(0, 0), (2, 0), (0, 2)])
	g.add_tri("C", [(1, -2), (2, 0), (0, 0)])
	g.glue_tris("A", 0, "B", 1)
	g.glue_tris("B", 0, "C", 1)
	g.nodes["A"]["bonds"][0].break_edge = premarked
	assert not g.compat_divisible("A")
	assert not g.compat_divisible("B")
	steps = []

	def record(t, message):
		if message.startswith("P"):
			steps.append((t, message.split(":", 1)[0]))

	assert g.refine_iterative("A", on_step=record)
	expected = [] if premarked else [("A", "P1")]
	assert steps == expected + [
		("A", "P2"), ("B", "P2"), ("C", "P4"), ("B", "P3"), ("A", "P3")
	]
	assert len(g) == 8  # One boundary split, then two paired splits.
	assert (1, 1) in g.nodes["A"]["verts"]
	assert not any(b.break_edge for t in g for b in g.nodes[t]["bonds"])
	assert not g.compat_stack
	assert_conforming(g)


def test_refine_iterative_stops_at_cycle():
	g = make_two_tris()
	g.add_tri("T2", VERT_POS)
	g.glue_tris(T0, 0, T1, 1)
	g.glue_tris(T1, 0, "T2", 1)
	g.glue_tris("T2", 0, T0, 1)
	assert not g.refine_iterative(T0)
	assert len(g) == 3
	assert not g.compat_stack
