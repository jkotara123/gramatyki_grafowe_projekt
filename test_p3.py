from test_common import VERT_POS, T0, T1
from common import TriMesh
from p3 import P3


def _make_valid_p3_graph(br_on_t0=True) -> TriMesh:
	g = TriMesh()
	g.add_tri(T0, list(VERT_POS))
	g.add_tri(T1, list(VERT_POS))
	# wspolna krawedz podzialu (bond 0 ma domyslnie RE=True)
	g.glue_tris(T0, 0, T1, 0)
	if br_on_t0:
		g.nodes[T0]["bonds"][0].break_edge = True
	else:
		g.nodes[T1]["bonds"][0].break_edge = True
	return g


def _assert_rhs_structure(g: TriMesh, t0_label: str, t1_label: str, n0_label: str, n1_label: str):
	rhs_nodes = {t0_label, t1_label, n0_label, n1_label}
	assert rhs_nodes.issubset(set(g.nodes))

	# kazdy z 4 trojkatow ma 3 bondy i dokladnie jeden RE=True
	for t in rhs_nodes:
		bonds = g.nodes[t]["bonds"]
		assert len(bonds) == 3
		assert sum(b.refine_edge for b in bonds) == 1
		assert len(g.nodes[t]["verts"]) == 3

	# cykl wewnetrzny: t0 <-> t1 <-> n1 <-> n0 <-> t0 (dwukierunkowy w DiGraph)
	internal_pairs = [
		(t0_label, t1_label),
		(t0_label, n0_label),
		(t1_label, n1_label),
		(n0_label, n1_label),
	]
	for u, v in internal_pairs:
		e_uv = g.get_edge_data(u, v)
		e_vu = g.get_edge_data(v, u)
		assert e_uv is not None, f"brak krawedzi {u} -> {v}"
		assert e_vu is not None, f"brak krawedzi {v} -> {u}"
		assert e_uv["from_bond"] == e_vu["to_bond"]
		assert e_uv["to_bond"] == e_vu["from_bond"]

		# wszystkie wewnetrzne bondy musza miec RE, B, BR = False
		bu = g.nodes[u]["bonds"][e_uv["from_bond"]]
		bv = g.nodes[v]["bonds"][e_vu["from_bond"]]
		for b in (bu, bv):
			assert not b.refine_edge
			assert not b.boundary
			assert not b.break_edge

	# brak przekatnych w cyklu 4 wierzcholkow
	assert not g.has_edge(t0_label, n1_label)
	assert not g.has_edge(n1_label, t0_label)
	assert not g.has_edge(t1_label, n0_label)
	assert not g.has_edge(n0_label, t1_label)


def test_p3_iff_valid_lhs():
	g = _make_valid_p3_graph(br_on_t0=True)
	assert P3(g, [T0, T1]).iff() is True
	assert P3(g, [T1, T0]).iff() is True


def test_p3_iff_wrong_node_count():
	g = _make_valid_p3_graph()
	g.add_tri("T2", list(VERT_POS))
	assert P3(g, [T0]).iff() is False
	assert P3(g, [T0, T1, "T2"]).iff() is False


def test_p3_iff_no_edge_between_nodes():
	g = TriMesh()
	g.add_tri(T0, list(VERT_POS))
	g.add_tri(T1, list(VERT_POS))
	g.nodes[T0]["bonds"][0].break_edge = True
	# brak krawedzi miedzy T0 i T1
	assert P3(g, [T0, T1]).iff() is False


def test_p3_iff_bad_attr_no_br():
	g = TriMesh()
	g.add_tri(T0, list(VERT_POS))
	g.add_tri(T1, list(VERT_POS))
	g.glue_tris(T0, 0, T1, 0)
	# zadna krawedz nie ma BR=True
	assert P3(g, [T0, T1]).iff() is False


def test_p3_iff_bad_attr_both_br():
	g = _make_valid_p3_graph(br_on_t0=True)
	g.nodes[T1]["bonds"][0].break_edge = True
	# oba trojkaty maja BR=True
	assert P3(g, [T0, T1]).iff() is False


def test_p3_iff_bad_attr_br_on_wrong_bond():
	g = TriMesh()
	g.add_tri(T0, list(VERT_POS))
	g.add_tri(T1, list(VERT_POS))
	g.glue_tris(T0, 0, T1, 0)
	# BR=True ustawione na bondzie 1, a nie na wspolnym bondzie 0
	g.nodes[T0]["bonds"][1].break_edge = True
	assert P3(g, [T0, T1]).iff() is False


def test_p3_iff_bad_attr_re_not_matching():
	# T0 bond 0 (RE=True, BR=True) polaczony z T1 bond 1 (RE=False)
	g = TriMesh()
	g.add_tri(T0, list(VERT_POS))
	g.add_tri(T1, list(VERT_POS))
	g.nodes[T0]["bonds"][0].break_edge = True
	g.glue_tris(T0, 0, T1, 1)
	assert P3(g, [T0, T1]).iff() is False

	# T0 bond 0 ma RE=False mimo BR=True
	g2 = _make_valid_p3_graph(br_on_t0=True)
	g2.nodes[T0]["bonds"][0].refine_edge = False
	assert P3(g2, [T0, T1]).iff() is False


def test_p3_apply_isomorphic_lhs():
	g = _make_valid_p3_graph(br_on_t0=True)
	# oznaczamy wybrane zewnetrzne bondy jako brzegowe, zeby sprawdzic zachowanie atrybutu B
	g.nodes[T0]["bonds"][1].boundary = True
	g.nodes[T0]["bonds"][2].boundary = False
	g.nodes[T1]["bonds"][1].boundary = False
	g.nodes[T1]["bonds"][2].boundary = True

	p = P3(g, [T0, T1])
	assert p.iff() is True
	p.apply()

	assert set(g.nodes) == {T0, T1, f"{T0}_1", f"{T1}_1"}
	# w izolowanym grafie powinno byc dokladnie 8 krawedzi skierowanych (4 nieskierowane w cyklu)
	assert len(g.edges) == 8
	_assert_rhs_structure(g, T0, T1, f"{T0}_1", f"{T1}_1")

	# sprawdzenie zachowania flagi boundary na zewnetrznych bondach (tych z RE=True)
	t0_ext_b = [b.boundary for t in (T0, f"{T0}_1") for b in g.nodes[t]["bonds"] if b.refine_edge]
	t1_ext_b = [b.boundary for t in (T1, f"{T1}_1") for b in g.nodes[t]["bonds"] if b.refine_edge]
	assert sorted(t0_ext_b) == [False, True]
	assert sorted(t1_ext_b) == [False, True]


def test_p3_apply_swapped_order():
	# BR=True na T1, ale podajemy [T0, T1] -> iff() zamienia t1 i t2
	g = _make_valid_p3_graph(br_on_t0=False)
	g.nodes[T1]["bonds"][1].boundary = True

	p = P3(g, [T0, T1])
	assert p.iff() is True
	p.apply()

	assert set(g.nodes) == {T0, T1, f"{T0}_1", f"{T1}_1"}
	assert len(g.edges) == 8
	_assert_rhs_structure(g, T0, T1, f"{T0}_1", f"{T1}_1")

	t1_ext_b = [b.boundary for t in (T1, f"{T1}_1") for b in g.nodes[t]["bonds"] if b.refine_edge]
	assert sorted(t1_ext_b) == [False, True]


def test_p3_apply_embedded_in_larger_graph():
	g = _make_valid_p3_graph(br_on_t0=False)

	# 4 zewnetrzni sasiedzi dla 4 zewnetrznych bondow T0 i T1 + 1 dalszy wierzcholek E_FAR
	for name in ("E0", "E1", "E2", "E3", "E_FAR"):
		g.add_tri(name, list(VERT_POS))

	g.glue_tris(T0, 1, "E0", 2)
	g.glue_tris(T0, 2, "E1", 2)
	g.glue_tris(T1, 1, "E2", 2)
	g.glue_tris(T1, 2, "E3", 2)
	# czesc wiekszego grafu niepolaczona bezposrednio z lewa strona produkcji
	g.glue_tris("E0", 1, "E_FAR", 1)
	g.nodes["E_FAR"]["refine"] = True
	g.nodes["E_FAR"]["bonds"][2].boundary = True

	p = P3(g, [T0, T1])
	assert p.iff() is True
	p.apply()

	n0, n1 = f"{T0}_1", f"{T1}_1"
	assert set(g.nodes) == {T0, T1, n0, n1, "E0", "E1", "E2", "E3", "E_FAR"}
	_assert_rhs_structure(g, T0, T1, n0, n1)

	# sprawdzenie poprawnej transformacji osadzenia dla E0, E1 (pochodzacych z T0)
	t0_side_targets = {}
	for ext in ("E0", "E1"):
		neigh_t, neigh_b = g.neigh(ext, 2)
		assert neigh_t in (T0, n0)
		assert g.neigh(neigh_t, neigh_b) == (ext, 2)
		assert g.nodes[neigh_t]["bonds"][neigh_b].refine_edge is True
		t0_side_targets[ext] = neigh_t
	# E0 i E1 musza byc podpiete do dwoch roznych polowek (T0 i T0_1)
	assert set(t0_side_targets.values()) == {T0, n0}

	# sprawdzenie poprawnej transformacji osadzenia dla E2, E3 (pochodzacych z T1)
	t1_side_targets = {}
	for ext in ("E2", "E3"):
		neigh_t, neigh_b = g.neigh(ext, 2)
		assert neigh_t in (T1, n1)
		assert g.neigh(neigh_t, neigh_b) == (ext, 2)
		assert g.nodes[neigh_t]["bonds"][neigh_b].refine_edge is True
		t1_side_targets[ext] = neigh_t
	assert set(t1_side_targets.values()) == {T1, n1}

	# sprawdzenie ze pozostala czesc wiekszego grafu nie zostala uszkodzona
	assert g.neigh("E0", 1) == ("E_FAR", 1)
	assert g.neigh("E_FAR", 1) == ("E0", 1)
	assert g.nodes["E_FAR"]["refine"] is True
	assert g.nodes["E_FAR"]["bonds"][2].boundary is True
	assert g.nodes["E_FAR"]["bonds"][0].refine_edge is True


def test_p3_apply_label_collision():
	# jesli etykieta T0_1 juz istnieje w grafie, apply() nie powinno jej nadpisac
	g = _make_valid_p3_graph(br_on_t0=True)
	g.add_tri(f"{T0}_1", list(VERT_POS))
	g.nodes[f"{T0}_1"]["refine"] = True

	p = P3(g, [T0, T1])
	assert p.iff() is True
	p.apply()

	assert len(g.nodes) == 5
	assert g.nodes[f"{T0}_1"]["refine"] is True
	assert f"{T0}_1_1" in g.nodes
	_assert_rhs_structure(g, T0, T1, f"{T0}_1_1", f"{T1}_1")
