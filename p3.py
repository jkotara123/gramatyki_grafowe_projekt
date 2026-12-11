from base import Rule


class P3(Rule):
	def iff(self):
		if len(self.ts) != 2 or any(t not in self.g for t in self.ts) or self.ts[0] == self.ts[1]:
			return False

		t1, t2 = self.tris[0], self.tris[1]
		t1_label, t2_label = self.ts[0], self.ts[1]

		# znalezc ktory vertex ma wszystkie br rowne False
		t1_br_count = sum([b.break_edge for b in t1["bonds"]])
		t2_br_count = sum([b.break_edge for b in t2["bonds"]])
		if (t1_br_count == 0) == (t2_br_count == 0):
			return False
		# t1 ma miec co najmniej jeden br, a t2 zadnego
		if t2_br_count > 0:
			t1, t2 = t2, t1
			t1_label, t2_label = t2_label, t1_label

		t1_brs = [b.b for b in filter(lambda b: b.break_edge, t1["bonds"])]
		
		# sprawdzic ze jest polaczony z tym drugim vertexem i jego bond jest br
		t2t1_edge = self.g.get_edge_data(t2_label, t1_label)
		if not t2t1_edge: 
			print(f"nie ma krawedzi pomiedzy, {self.g[t2_label]}")
			return False
		if t2t1_edge["to_bond"] not in t1_brs: 
			print(f"jest krawedz ale nie do tego bondu, {t2t1_edge["to_bond"], t1_brs}")
			return False  

		t1_br = filter(lambda b: b.b == t2t1_edge["to_bond"], t1["bonds"]).__next__()
		t2_b = filter(lambda b: b.b == t2t1_edge["from_bond"], t2["bonds"]).__next__()

		# sprawdzic ze RE sie zgadza na nich
		if not (t1_br.refine_edge and t2_b.refine_edge): 
			print(f"RE sie nie zgadzaja, t1: {t1_br.refine_edge}, t2:{t2_b.refine_edge}")
			return False

		self.t1_br = t1_br
		self.t1_label = t1_label	
		self.t2_b = t2_b
		self.t2_label = t2_label
		self.t2t1_edge = t2t1_edge
		return True

	def apply(self):
		if not self.iff():
			return False
		t1_label, t2_label = self.t1_label, self.t2_label
		t1, t2 = self.g.nodes[t1_label], self.g.nodes[t2_label]

		# wybrac bond (b + 1) % 3 wzgledem wspolnej krawedzi w t1 (t1_inter_bond) oraz (b - 1) % 3 (t1_stay_bond)
		t1_inter_idx = (self.t1_br.b + 1) % 3
		t1_stay_idx = (self.t1_br.b - 1) % 3
		t1_inter_bond = next(b for b in t1["bonds"] if b.b == t1_inter_idx)
		t1_stay_bond = next(b for b in t1["bonds"] if b.b == t1_stay_idx)
		t1_neigh, t1_neigh_bond = self.g.neigh(t1_label, t1_inter_bond.b)

		# wyznaczyc wierzcholki po podziale wspolnej krawedzi w punkcie srodkowym M1 (Calculate1/Calculate2)
		b1 = self.t1_br.b
		t1_verts = list(t1["verts"])
		a1, b1_v, c1 = t1_verts[b1], t1_verts[(b1 + 1) % 3], t1_verts[(b1 + 2) % 3]
		m1 = ((a1[0] + b1_v[0]) / 2, (a1[1] + b1_v[1]) / 2)
		t1_verts[(b1 + 1) % 3] = m1
		t1["verts"] = t1_verts

		# dodac nowy node w grafie (n1) z wierzcholkami [B1, C1, M1] (bond 0: B1->C1, bond 1: C1->M1, bond 2: M1->B1)
		n1_label = f"{t1_label}_1"
		while n1_label in self.g:
			n1_label += "_1"
		self.g.add_tri(n1_label, [b1_v, c1, m1])
		n1 = self.g.nodes[n1_label]

		# przepiąć wszystkie krawedzie ktore byly do bondu t1_inter_bond teraz do wybranego bondu zewnętrznego w n1; skopiować B i BR z t1_inter_bond oraz ustawić na tym bondzie w n1 RE = True
		n1_ext_bond = n1["bonds"][0]
		n1_ext_bond.refine_edge = True
		n1_ext_bond.boundary = t1_inter_bond.boundary
		n1_ext_bond.break_edge = t1_inter_bond.break_edge
		if t1_neigh is not None:
			self.g.remove_edge(t1_label, t1_neigh)
			if self.g.has_edge(t1_neigh, t1_label):
				self.g.remove_edge(t1_neigh, t1_label)
			self.g.glue_tris(n1_label, n1_ext_bond.b, t1_neigh, t1_neigh_bond)

		# polaczyc n1 z t1 od tego bondu t1_inter_bond; oba bondy połączone powinny mieć RE,B,BR = 0
		n1_t1_bond = n1["bonds"][1]
		for b in (t1_inter_bond, n1_t1_bond):
			b.refine_edge = False
			b.boundary = False
			b.break_edge = False
		self.g.glue_tris(t1_label, t1_inter_bond.b, n1_label, n1_t1_bond.b)


		# wybrac bond (b - 1) % 3 wzgledem wspolnej krawedzi w t2 (t2_inter_bond) oraz (b + 1) % 3 (t2_stay_bond)
		t2_inter_idx = (self.t2_b.b - 1) % 3
		t2_stay_idx = (self.t2_b.b + 1) % 3
		t2_inter_bond = next(b for b in t2["bonds"] if b.b == t2_inter_idx)
		t2_stay_bond = next(b for b in t2["bonds"] if b.b == t2_stay_idx)
		t2_neigh, t2_neigh_bond = self.g.neigh(t2_label, t2_inter_bond.b)

		# wyznaczyc wierzcholki po podziale wspolnej krawedzi w punkcie srodkowym M2 (Calculate1/Calculate2)
		b2 = self.t2_b.b
		t2_verts = list(t2["verts"])
		a2, b2_v, c2 = t2_verts[b2], t2_verts[(b2 + 1) % 3], t2_verts[(b2 + 2) % 3]
		m2 = ((a2[0] + b2_v[0]) / 2, (a2[1] + b2_v[1]) / 2)
		t2_verts[b2] = m2
		t2["verts"] = t2_verts

		# dodac nowy node w grafie (n2) z wierzcholkami [C2, A2, M2] (bond 0: C2->A2, bond 1: A2->M2, bond 2: M2->C2)
		n2_label = f"{t2_label}_1"
		while n2_label in self.g:
			n2_label += "_1"
		self.g.add_tri(n2_label, [c2, a2, m2])
		n2 = self.g.nodes[n2_label]

		# przepiąć wszystkie krawedzie ktore byly do bondu t2_inter_bond teraz do wybranego bondu zewnętrznego w n2; skopiować B i BR z t2_inter_bond oraz ustawić na tym bondzie w n2 RE = True
		n2_ext_bond = n2["bonds"][0]
		n2_ext_bond.refine_edge = True
		n2_ext_bond.boundary = t2_inter_bond.boundary
		n2_ext_bond.break_edge = t2_inter_bond.break_edge
		if t2_neigh is not None:
			self.g.remove_edge(t2_label, t2_neigh)
			if self.g.has_edge(t2_neigh, t2_label):
				self.g.remove_edge(t2_neigh, t2_label)
			self.g.glue_tris(n2_label, n2_ext_bond.b, t2_neigh, t2_neigh_bond)

		# polaczyc n2 z t2 od tego bondu t2_inter_bond; oba bondy połączone powinny mieć RE,B,BR = 0
		n2_t2_bond = n2["bonds"][2]
		for b in (t2_inter_bond, n2_t2_bond):
			b.refine_edge = False
			b.boundary = False
			b.break_edge = False
		self.g.glue_tris(t2_label, t2_inter_bond.b, n2_label, n2_t2_bond.b)


		# połączyć n1 i n2; oba bondy połączone powinny mieć RE,B,BR = 0
		n1_n2_bond = n1["bonds"][2]
		n2_n1_bond = n2["bonds"][1]
		for b in (n1_n2_bond, n2_n1_bond):
			b.refine_edge = False
			b.boundary = False
			b.break_edge = False
		self.g.glue_tris(n1_label, n1_n2_bond.b, n2_label, n2_n1_bond.b)

		# wyzerować RE i BR na starej wspólnej krawędzi t1 <-> t2 (t1_br oraz t2_b) oraz ustawić B = B1 (z t2)
		self.t1_br.boundary = self.t2_b.boundary
		for b in (self.t1_br, self.t2_b):
			b.refine_edge = False
			b.break_edge = False

		# na pozostałych (nieprzepiętych) zewnętrznych bondach w t1 i t2 ustawić RE = True (zachowując ich obecne B i BR)
		t1_stay_bond.refine_edge = True
		t2_stay_bond.refine_edge = True
		t1["refine"] = False
		t2["refine"] = False
		return True
		