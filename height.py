from math import inf
from common import TriMesh
from PIL import Image
import numpy as np


def load_image(fp):
	im = Image.open(fp).convert("L")
	return np.asarray(im)


class HeightTriMesh(TriMesh):
	def __init__(self, heightmap):
		super().__init__()
		self.heightmap = heightmap

	def tri_vert_bounds(self, tri, up=True):
		"""Get vertex bounds for a given triangle."""
		verts = tri["verts"]
		min_x, min_y = +inf, +inf
		max_x, max_y = -inf, -inf
		xli, xui, yli, yui = None, None, None, None
		for i, vert in enumerate(verts):
			x, y = vert
			if x < min_x:
				xli = i
			if x > max_x:
				xui = i
			if y < min_y:
				yli = i
			if y > max_y:
				yui = i
		
		return (verts[xli], verts[yli]), (verts[xui], verts[yui])

	def edge_opposite(self, b):
		b += 2
		if b > 2:
			b -= 3
		return b

	def edge_func(self, t, b):
		vp0, vp1 = self.vert_pos(t, b)
		return EdgeFunc(vp0, vp1)

	def error(self, t):
		tri = self.nodes[t]
		# actual height at triangle vertices
		hs = [self.heightmap[p] for p in tri["verts"]]
		# triangle bounds
		(x0, y0), (x1, y1) = self.tri_vert_bounds(tri)
		# edge functions delimit the triangle area
		edge_funcs = [self.edge_func(t, b) for b in range(3)]
		# setup edge distances for iteration
		es = [e(x0, y0) for e in edge_funcs]
		# for blending - delta edge distance to peak-opposites
		ovps = [self.vert_pos(t, self.edge_opposite(b)) for b in range(3)]
		des = [1 / e(*vp) for e, vp in zip(edge_funcs, ovps)]

		x = x0
		dir = +1
		err = 0
		for y in range(y0, y1 + 1):
			while x >= x0 and x <= x1:
				# check if within the triangle
				if not any([e < 0 for e in es]):
					print(x, y)
					# actual height
					h = self.heightmap[x, y]
					# blended height
					z = blend(hs, es, des)
					# accumulate error
					err += abs(h - z)
				# step left or right, depending on dir
				for i, e in enumerate(edge_funcs):
					es[i] += dir * e.dx

			# step down
			for i, e in enumerate(edge_funcs):
				es[i] += e.dy

			dir = -dir

		return err


def blend(vs, es, des):
	# to barycentric coords
	bc = [1 - e * de for e, de in zip(es, des)]
	# blending values
	return sum([c * v for v, c in zip(vs, bc)])


class EdgeFunc:
	def __init__(self, v0, v1):
		x0, y0 = v0
		x1, y1 = v1
		self.x0 = x0
		self.y0 = y0
		self.dx = x1 - x0
		self.dy = y1 - y0

	def __call__(self, x, y):
		return (x - self.x0) * self.dx - (y - self.y0) * self.dy
