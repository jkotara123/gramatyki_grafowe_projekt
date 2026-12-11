from common import TriMesh
from test_common import T0, T1, make_two_tris
from p0 import P0



def test_p0_basic():
	g = make_two_tris()
	g.glue_tris(T0, 0, T1, 0)
	p = P0(g, [T0])
	tri = g.nodes[T0]
	assert not tri["refine"]
	assert p.iff()
	p.apply()
	g.assert_tri(T0)
	tri = g.nodes[T0]
	assert tri["refine"]
	assert not p.iff()


def test_p0_no_refine_edge():
	g = make_two_tris()
	g.glue_tris(T0, 0, T1, 0)
	p = P0(g, [T0])
	tri = g.nodes[T0]
	tri["bonds"][0].refine_edge = 0
	assert not tri["refine"]
	assert not p.iff()


def test_p0_no_neighbour():
	g = TriMesh()
	g.add_tri(T0, [(1,1), (1,0), (0,0)])
	p = P0(g, [T0])
	tri = g.nodes[T0]
	assert not tri["refine"]
	assert p.iff()


def test_p0_no_shared_refine_edge():
	g = make_two_tris()
	g.glue_tris(T0, 0, T1, 1)
	p = P0(g, [T0])
	tri = g.nodes[T0]
	tri["bonds"][0].refine_edge = 0
	assert not tri["refine"]
	assert not p.iff()