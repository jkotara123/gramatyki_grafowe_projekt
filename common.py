from math import sqrt
import networkx as nx
# Rules
from p0 import P0
from p1 import P1
from p2 import P2
from p3 import P3
from p4 import P4


def norm(point0, point1):
	x0, y0 = point0
	x1, y1 = point1
	dx, dy = x0 - x1, y0 - y1
	return sqrt(dx*dx + dy*dy)


class Bond:
	"""CP-graph bond. Index in triangle is indicated by the b field. """
	def __init__(self, b, refine_edge=False, boundary=True, break_edge=False):
		self.b = b
		self.refine_edge = refine_edge
		self.boundary = boundary
		self.break_edge = break_edge


class TriMesh(nx.DiGraph):
	"""Badly implemented representation of the CP-graph. """

	def __init__(self):
		"""Initalize empty CP-graph with an empty compatible stack. """
		super().__init__() # initialize the parent class
		self.compat_stack = [] # compatible triangles stack

	def add_tri(self, label, vert_pos, refine_b=0):
		"""Add new triangle. Vertex positions should consist of 3 coord pairs: 
		`[(x0,y0), (x1,y1), (x2,y2)]`. """
		assert len(vert_pos) == 3
		self.add_node(
			label, 
			refine=False, # mark for refinement
			# TODO: maybe pick the longest edge and not just the first?
			# (see "Newest Vertex Bisection of Triangles Algorithm" page 7)
			bonds=[Bond(b, refine_edge=b==refine_b) for b in range(3)], # bonds
			verts=vert_pos # vertex positions
		)

	def glue_tris(self, t0, b0, t1, b1):
		"""Glue two triangles to each other, forming an edge. """
		# TODO: handle vertex positions?
		self.add_edge(
			t0, t1,
			from_bond=b0, to_bond=b1
		)
		self.add_edge(
			t1, t0,
			from_bond=b1, to_bond=b0
		)
		# mark as non-boundary
		self.nodes[t0]["bonds"][b0].boundary = False
		self.nodes[t1]["bonds"][b1].boundary = False

	def neigh(self, t, b):
		"""Get neighbour of the triangle at bond index - return neighbouring
		triangle key and its bond index, which this triangle is connected to.
		If this bond is not connected anywhwere, return None pair. """
		for neigh_tri, edge in self.adj[t].items():
			if edge["from_bond"] == b:
				return neigh_tri, edge["to_bond"]

		return None, None

	def vert_pos(self, t, b):
		"""Get vertex positions for the given bond (triangle edge). """
		tri = self.nodes[t]
		v0 = b
		v1 = b + 1
		if v1 > 2:
			v1 -= 3
		verts = tri["verts"]
		return verts[v0], verts[v1]

	def peak_opposite(self, t):
		"""Obtain edge that is opposite to the peak vertex. Also the returned 
		bond is marked as to be refined."""
		tri = self.nodes[t]
		# find refinement edge
		for bond in tri["bonds"]:
			if bond.refine_edge:
				return bond

		return None

	def compat_divisible(self, t):
		"""Test if triangle is compatibly divisible. """
		# find refinement edge
		refine_edge_bond = self.peak_opposite(t)
		# no refinement edge found
		if refine_edge_bond is None:
			return False
		if refine_edge_bond.boundary:
			return True
		# get adjacent triangle for that edge
		neigh_t, neigh_b = self.neigh(t, refine_edge_bond.b)
		# no neighbour - not a refinement edge
		if neigh_t is None:
			return False
		neigh_tri = self.nodes[neigh_t]
		neigh_bond = neigh_tri["bonds"][neigh_b]
		return neigh_bond.refine_edge

	def refine(self, t, *, on_step=None):
		"""Try to split a marked edge; return False if no split occurred."""
		bond = self.peak_opposite(t)
		if bond is None or not bond.break_edge:
			return False

		p4 = P4(self, [t])
		if p4.iff():
			p4.apply()
			self.nodes[t]["refine"] = False
			if on_step is not None:
				on_step(t, "P4: split at the boundary")
			return True

		po_t, _ = self.neigh(t, bond.b)
		if po_t is None:
			return False
		p3 = P3(self, [t, po_t])
		if p3.iff() and p3.apply():
			self.nodes[t]["refine"] = False
			self.nodes[po_t]["refine"] = False
			if on_step is not None:
				on_step(t, f"P3: split together with {po_t}")
			return True

		p2 = P2(self, [t, po_t])
		if p2.iff() and p2.apply() and on_step is not None:
			on_step(t, f"P2: passed the break mark to {po_t}")
		return False


	def refine_iterative(self, start, *, on_step=None):
		"""Bisect the starting triangle's refinement edge without recursion.

		Split blocking neighbours first, then retry their waiting triangles.
		Return False if blocked or cyclic; earlier splits are not rolled back.
		The optional on_step(label, message) callback observes the live mesh.
		"""
		if start not in self:
			if on_step is not None:
				on_step(start, "Stopped: triangle not found")
			return False

		# Initialize only the starting triangle. P2 marks any blockers.
		bond = self.peak_opposite(start)
		if bond is None:
			if on_step is not None:
				on_step(start, "Stopped: no refinement edge")
			return False
		p0 = P0(self, [start])
		if p0.iff():
			p0.apply()
			if on_step is not None:
				on_step(start, "P0: marked the triangle for refinement")
		elif not self.nodes[start]["refine"]:
			# P0 requires compatibility; register the pending request here so
			# P1 can mark the edge and P2 can resolve the dependency.
			self.nodes[start]["refine"] = True
			if on_step is not None:
				on_step(start, "Marked a pending refinement request")
		if not bond.break_edge:
			p1 = P1(self, [start])
			if not p1.apply():
				if on_step is not None:
					on_step(start, "Stopped: cannot mark the refinement edge")
				return False
			if on_step is not None:
				on_step(start, "P1: marked the refinement edge for splitting")

		stack = self.compat_stack
		stack.append(start)
		active = {start}
		try:
			while stack:
				t = stack[-1]
				if on_step is not None:
					on_step(t, "Considering triangle")
				if self.refine(t, on_step=on_step):
					active.remove(stack.pop())
					continue

				bond = self.peak_opposite(t)
				if bond is None or bond.boundary:
					if on_step is not None:
						on_step(t, "Stopped: cannot split this triangle")
					return False
				neighbour, _ = self.neigh(t, bond.b)
				if neighbour is None or neighbour in active or self.compat_divisible(t):
					if on_step is not None:
						reason = "dependency cycle" if neighbour in active else "cannot split this triangle"
						on_step(t, f"Stopped: {reason}")
					return False
				neighbour_bond = self.peak_opposite(neighbour)
				if neighbour_bond is None or not neighbour_bond.break_edge:
					if on_step is not None:
						on_step(t, f"Stopped: cannot mark the refinement edge of {neighbour}")
					return False
				# A split may move this glue to a new child. Keep only the
				# waiting triangle on the stack and look up its glue on retry.
				stack.append(neighbour)
				active.add(neighbour)
			return True
		finally:
			stack.clear()

	def assert_tri(self, t):
		"""Assert that the triangle is valid. """
		# Check if not too many edges are connected
		assert self.out_degree[t] <= 3
		# Check triangle data integrity
		tri = self.nodes[t]
		bonds = tri["bonds"]
		assert len(bonds) == 3
		# Check if there is one and only one refinement edge
		refine_edge_cnt = sum(
			bond.refine_edge 
			for bond in bonds
		)
		assert refine_edge_cnt == 1


def quad_mesh():
	center = (0,0)
	ll, lu, ul, uu = (-1,-1), (-1,+1), (+1,-1), (+1,+1)
	g = TriMesh()
	# counter-clockwise verts order
	g.add_tri(0, [uu, lu, center])
	g.add_tri(1, [lu, ll, center])
	g.add_tri(2, [ll, ul, center])
	g.add_tri(3, [ul, uu, center])
	# counter-clockwise & bond 1 to bond 2
	g.glue_tris(0, 1, 1, 2)
	g.glue_tris(1, 1, 2, 2)
	g.glue_tris(2, 1, 3, 2)
	g.glue_tris(3, 1, 0, 2)
	return g
