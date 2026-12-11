from base import Rule


class P4(Rule):
	def iff(self):
		if len(self.tris) != 1: return False

		re_bond = self.g.peak_opposite(self.ts[0])
		if re_bond is None: return False

		# BR == 1, B == 1, RE == 1 na jednym bondzie
		if not (re_bond.refine_edge and re_bond.boundary and re_bond.break_edge):
			return False

		self.re_bond = re_bond
		return True

	def apply(self):
		g = self.g
		t_label = self.ts[0]
		t = g.nodes[t_label]

		# snapshot atrybutow starych bondow przed modyfikacja
		old = {b.b: (b.boundary, b.break_edge) for b in t["bonds"]}
		r = self.re_bond.b
		r1, r2 = (r + 1) % 3, (r + 2) % 3  # r1: B->C, r2: C->A

		# wierzcholki
		A, B, C = t["verts"][r], t["verts"][r1], t["verts"][r2]
		M = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)

		# sasiedzi na zewnetrznych bondach (przed usunieciem krawedzi)
		bc_neigh, bc_neigh_bond = g.neigh(t_label, r1)  # przejdzie do n
		ca_neigh, ca_neigh_bond = g.neigh(t_label, r2)  # zostaje przy t

		# odepnij t od wszystkich sasiadow
		for nb in (bc_neigh, ca_neigh):
			if nb is not None:
				if g.has_edge(t_label, nb): g.remove_edge(t_label, nb)
				if g.has_edge(nb, t_label): g.remove_edge(nb, t_label)

		# nowy trojkat n = [M, B, C]
		n_label = f"{t_label}_1"
		while n_label in g:
			n_label += "_1"
		g.add_tri(n_label, [M, B, C])
		n = g.nodes[n_label]

		# t (stary) zmieniamy w [A, M, C]
		t["verts"] = [A, M, C]

		def set_bond(bond, re, b, br):
			bond.refine_edge, bond.boundary, bond.break_edge = re, b, br

		# t: bond0 = A-M (polowka brzegu), bond1 = M-C (nowa krawedz), bond2 = C-A (stary r2)
		set_bond(t["bonds"][0], False, True, False)
		set_bond(t["bonds"][1], False, False, False)
		set_bond(t["bonds"][2], True, *old[r2])

		# n: bond0 = M-B (polowka brzegu), bond1 = B-C (stary r1), bond2 = C-M (nowa krawedz)
		set_bond(n["bonds"][0], False, True, False)
		set_bond(n["bonds"][1], True, *old[r1])
		set_bond(n["bonds"][2], False, False, False)

		# polacz t i n po nowej krawedzi
		g.glue_tris(t_label, 1, n_label, 2)

		# przywroc sasiadow
		if ca_neigh is not None:
			g.glue_tris(t_label, 2, ca_neigh, ca_neigh_bond)
		if bc_neigh is not None:
			g.glue_tris(n_label, 1, bc_neigh, bc_neigh_bond)
		t["refine"] = False
		return True
