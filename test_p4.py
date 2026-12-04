from test_common import T0, T1
from common import TriMesh
from p4 import P4

# A=(0,0), B=(4,0), C=(0,4); bond 0 = A-B (RE), bond 1 = B-C, bond 2 = C-A
VERTS = [(0, 0), (4, 0), (0, 4)]

# test_p4_iff_valid_lhs: poprawna lewa strona (RE=B=BR=1 na jednym bondzie) jest akceptowana.
# test_p4_iff_wrong_node_count: iff() odrzuca listę trójkątów o długości innej niż 1.
# test_p4_iff_bad_attr_no_br: brak BR na bondzie RE powoduje odrzucenie.
# test_p4_iff_bad_attr_no_boundary: brak B na bondzie RE powoduje odrzucenie.
# test_p4_iff_bad_attr_no_re: gdy RE leży na innym bondzie niż B i BR, produkcja jest odrzucana.
# test_p4_iff_bad_attr_b_br_on_wrong_bond: B i BR na zwykłym bondzie (bez RE) nie wystarczają do dopasowania.
# test_p4_apply_isomorphic_lhs: po apply() w izolowanym grafie są dokładnie 2 trójkąty połączone jedną wspólną krawędzią o wyzerowanych atrybutach.
# test_p4_apply_vertices: wierzchołki dzieci to [A, M, C] i [M, B, C], gdzie M jest środkiem krawędzi refinementu.
# test_p4_apply_boundary_halves: połówki starej krawędzi brzegowej mają RE=0, B=1, BR=0.
# test_p4_apply_copies_outer_attrs: zewnętrzne bondy dzieci dostają RE=1 oraz skopiowane B i BR ze starego trójkąta.
# test_p4_apply_re_on_other_bond: produkcja działa też, gdy RE jest na bondzie innym niż 0 (poprawne wierzchołki i kopiowanie atrybutów dla r=1).
# test_p4_apply_embedded_in_larger_graph: sąsiedzi są poprawnie przepięci (C–A zostaje przy t, B–C przechodzi do n), a reszta grafu pozostaje nietknięta.
# test_p4_apply_label_collision: gdy etykieta T0_1 już istnieje, nowy trójkąt dostaje T0_1_1 i istniejący węzeł nie jest nadpisany.


def _make_valid_p4_graph() -> TriMesh:
	g = TriMesh()
	g.add_tri(T0, list(VERTS))
	# RE=B=BR=1 na bondzie 0 (RE jest tam domyslnie)
	b = g.nodes[T0]["bonds"][0]
	b.boundary = True
	b.break_edge = True
	return g


def _assert_rhs_structure(g: TriMesh, t_label: str, n_label: str):
	assert {t_label, n_label}.issubset(set(g.nodes))

	# kazdy z 2 trojkatow ma 3 bondy, dokladnie jeden RE=True i 3 wierzcholki
	for t in (t_label, n_label):
		bonds = g.nodes[t]["bonds"]
		assert len(bonds) == 3
		assert sum(b.refine_edge for b in bonds) == 1
		assert len(g.nodes[t]["verts"]) == 3
		g.assert_tri(t)

	# wspolna krawedz peak-M, dwukierunkowa
	e_tn = g.get_edge_data(t_label, n_label)
	e_nt = g.get_edge_data(n_label, t_label)
	assert e_tn is not None and e_nt is not None
	assert e_tn["from_bond"] == e_nt["to_bond"]
	assert e_tn["to_bond"] == e_nt["from_bond"]

	# wewnetrzne bondy musza miec RE, B, BR = False
	bt = g.nodes[t_label]["bonds"][e_tn["from_bond"]]
	bn = g.nodes[n_label]["bonds"][e_nt["from_bond"]]
	for b in (bt, bn):
		assert not b.refine_edge
		assert not b.boundary
		assert not b.break_edge


def test_p4_iff_valid_lhs():
	g = _make_valid_p4_graph()
	assert P4(g, [T0]).iff() is True


def test_p4_iff_wrong_node_count():
	g = _make_valid_p4_graph()
	g.add_tri(T1, list(VERTS))
	assert P4(g, []).iff() is False
	assert P4(g, [T0, T1]).iff() is False


def test_p4_iff_bad_attr_no_br():
	g = _make_valid_p4_graph()
	g.nodes[T0]["bonds"][0].break_edge = False
	assert P4(g, [T0]).iff() is False


def test_p4_iff_bad_attr_no_boundary():
	g = _make_valid_p4_graph()
	g.nodes[T0]["bonds"][0].boundary = False
	assert P4(g, [T0]).iff() is False


def test_p4_iff_bad_attr_no_re():
	g = _make_valid_p4_graph()
	# B i BR na bondzie 0, ale RE przeniesione na inny bond
	g.nodes[T0]["bonds"][0].refine_edge = False
	g.nodes[T0]["bonds"][1].refine_edge = True
	assert P4(g, [T0]).iff() is False


def test_p4_iff_bad_attr_b_br_on_wrong_bond():
	g = TriMesh()
	g.add_tri(T0, list(VERTS))
	# RE (bond 0) bez B/BR, a B i BR na zwyklym bondzie 1
	b1 = g.nodes[T0]["bonds"][1]
	b1.boundary = True
	b1.break_edge = True
	assert P4(g, [T0]).iff() is False


def test_p4_apply_isomorphic_lhs():
	g = _make_valid_p4_graph()
	p = P4(g, [T0])
	assert p.iff() is True
	p.apply()

	n = f"{T0}_1"
	assert set(g.nodes) == {T0, n}
	# izolowany graf: dokladnie 2 krawedzie skierowane (1 nieskierowana)
	assert len(g.edges) == 2
	_assert_rhs_structure(g, T0, n)


def test_p4_apply_vertices():
	g = _make_valid_p4_graph()
	p = P4(g, [T0])
	assert p.iff() is True
	p.apply()

	A, B, C, M = (0, 0), (4, 0), (0, 4), (2, 0)
	assert list(g.nodes[T0]["verts"]) == [A, M, C]
	assert list(g.nodes[f"{T0}_1"]["verts"]) == [M, B, C]


def test_p4_apply_boundary_halves():
	# polowki starej krawedzi brzegowej: RE=0, B=1, BR=0
	g = _make_valid_p4_graph()
	p = P4(g, [T0])
	assert p.iff() is True
	p.apply()

	for label in (T0, f"{T0}_1"):
		half = g.nodes[label]["bonds"][0]
		assert half.refine_edge is False
		assert half.boundary is True
		assert half.break_edge is False


def test_p4_apply_copies_outer_attrs():
	g = _make_valid_p4_graph()
	# bond 1 (B-C) i bond 2 (C-A) maja rozne B i BR
	g.nodes[T0]["bonds"][1].boundary = True
	g.nodes[T0]["bonds"][1].break_edge = False
	g.nodes[T0]["bonds"][2].boundary = False
	g.nodes[T0]["bonds"][2].break_edge = True

	p = P4(g, [T0])
	assert p.iff() is True
	p.apply()

	n = f"{T0}_1"
	# B-C trafia do n (bond 1), C-A zostaje w t (bond 2); oba z RE=True
	nb = g.nodes[n]["bonds"][1]
	assert (nb.refine_edge, nb.boundary, nb.break_edge) == (True, True, False)
	tb = g.nodes[T0]["bonds"][2]
	assert (tb.refine_edge, tb.boundary, tb.break_edge) == (True, False, True)


def test_p4_apply_re_on_other_bond():
	# RE nie na bondzie 0: bond 1 (B-C) jest krawedzia refinementu
	g = TriMesh()
	g.add_tri(T0, list(VERTS))
	g.nodes[T0]["bonds"][0].refine_edge = False
	b = g.nodes[T0]["bonds"][1]
	b.refine_edge = True
	b.boundary = True
	b.break_edge = True

	p = P4(g, [T0])
	assert p.iff() is True
	p.apply()

	# r=1: A=(4,0), B=(0,4), C=(0,0), M=(2,2)
	A, B, C, M = (4, 0), (0, 4), (0, 0), (2, 2)
	n = f"{T0}_1"
	assert list(g.nodes[T0]["verts"]) == [A, M, C]
	assert list(g.nodes[n]["verts"]) == [M, B, C]
	_assert_rhs_structure(g, T0, n)


def test_p4_apply_embedded_in_larger_graph():
	g = _make_valid_p4_graph()

	for name in ("E0", "E1", "E_FAR"):
		g.add_tri(name, list(VERTS))

	# E1 na bondzie 1 (B-C), E0 na bondzie 2 (C-A)
	g.glue_tris(T0, 1, "E1", 2)
	g.glue_tris(T0, 2, "E0", 2)
	g.glue_tris("E0", 1, "E_FAR", 1)
	g.nodes["E_FAR"]["refine"] = True
	g.nodes["E_FAR"]["bonds"][2].boundary = True

	p = P4(g, [T0])
	assert p.iff() is True
	p.apply()

	n = f"{T0}_1"
	assert set(g.nodes) == {T0, n, "E0", "E1", "E_FAR"}
	_assert_rhs_structure(g, T0, n)

	# E0 (bond C-A) zostaje przy T0 na jego bondzie 2
	assert g.neigh("E0", 2) == (T0, 2)
	assert g.neigh(T0, 2) == ("E0", 2)
	assert g.nodes[T0]["bonds"][2].refine_edge is True

	# E1 (bond B-C) przechodzi do nowego trojkata na jego bond 1
	assert g.neigh("E1", 2) == (n, 1)
	assert g.neigh(n, 1) == ("E1", 2)
	assert g.nodes[n]["bonds"][1].refine_edge is True

	# T0 nie jest juz polaczony z E1
	assert not g.has_edge(T0, "E1")
	assert not g.has_edge("E1", T0)

	# reszta grafu nietknieta
	assert g.neigh("E0", 1) == ("E_FAR", 1)
	assert g.neigh("E_FAR", 1) == ("E0", 1)
	assert g.nodes["E_FAR"]["refine"] is True
	assert g.nodes["E_FAR"]["bonds"][2].boundary is True
	assert g.nodes["E_FAR"]["bonds"][0].refine_edge is True


def test_p4_apply_label_collision():
	# jesli etykieta T0_1 juz istnieje w grafie, apply() nie powinno jej nadpisac
	g = _make_valid_p4_graph()
	g.add_tri(f"{T0}_1", list(VERTS))
	g.nodes[f"{T0}_1"]["refine"] = True

	p = P4(g, [T0])
	assert p.iff() is True
	p.apply()

	assert len(g.nodes) == 3
	assert g.nodes[f"{T0}_1"]["refine"] is True
	assert f"{T0}_1_1" in g.nodes
	assert list(g.nodes[f"{T0}_1_1"]["verts"]) == [(2, 0), (4, 0), (0, 4)]