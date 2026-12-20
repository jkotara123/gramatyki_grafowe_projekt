from math import inf, floor, ceil
from common import TriMesh
from PIL import Image
import numpy as np


def load_image(fp):
	im = Image.open(fp).convert("L")
	return np.asarray(im)


class HeightTriMesh(TriMesh):
	def __init__(self, heightmap):
		super().__init__()
		self.sampler = BilinearSampler(heightmap)

	def tri_vert_bounds(self, tri, up=True):
		"""Get vertex bounds for a given triangle."""
		verts = tri["verts"]
		min_x, min_y = +inf, +inf
		max_x, max_y = -inf, -inf
		xli, xui, yli, yui = None, None, None, None
		for i, vert in enumerate(verts):
			x, y = vert
			if x < min_x:
				min_x = x
				xli = i
			if x > max_x:
				max_x = x
				xui = i
			if y < min_y:
				min_y = y
				yli = i
			if y > max_y:
				max_y = y
				yui = i

		xl, _ = verts[xli]
		_, yl = verts[yli]
		xu, _ = verts[xui]
		_, yu = verts[yui]
		return (floor(xl), floor(yl)), (ceil(xu), ceil(yu))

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
		hs = [self.sampler[x, y] for x, y in tri["verts"]]
		# triangle bounds
		(x0, y0), (x1, y1) = self.tri_vert_bounds(tri)
		# edge functions delimit the triangle area
		edge_funcs = [self.edge_func(t, b) for b in range(3)]
		# for blending - delta edge distance to peak-opposites
		ovps = [tri["verts"][self.edge_opposite(b)] for b in range(3)]
		des = [1 / e(*vp) for e, vp in zip(edge_funcs, ovps)]

		err = 0
		dir = +1
		for y in range(y0, y1 + 1):
			# Start each row at the correct x bound for the scan direction.
			x = x0 if dir == +1 else x1
			# Evaluate edge functions at the row's starting pixel.
			es = [e(x, y) for e in edge_funcs]

			while x >= x0 and x <= x1:
				# check if within the triangle (all edge functions >= 0 for CCW)
				if not any([e < 0 for e in es]):
					# actual height
					h = self.sampler[x, y]
					# blended height
					z = blend(hs, es, des)
					# accumulate error
					err += abs(h - z)
				# step left or right: dE/dx = dy
				for i, e in enumerate(edge_funcs):
					es[i] += dir * e.dy
				x += dir

			dir = -dir

		return err


class BilinearSampler:
	def __init__(self, im):
		self.im = im
		w, h = im.shape
		self.xe = w - 1
		self.ye = h - 1

	def pixel(self, i, j):
		ic = min(max(i, 0), self.xe)
		jc = min(max(j, 0), self.ye)
		return self.im[ic, jc]

	def lerp_x(self, i, j, w):
		l0 = self.pixel(i + 0, j)
		l1 = self.pixel(i + 1, j)
		return lerp(l0, l1, w)

	def __getitem__(self, p):
		x, y = p
		i = floor(x)
		j = floor(y)
		# interpolate in x-axis
		w = x - i
		l0 = self.lerp_x(i, j + 0, w)
		l1 = self.lerp_x(i, j + 1, w)
		# interpolate in y-axis
		return lerp(l0, l1, y - j)


def lerp(u, v, w):
	return u * (1.0 - w) + v * w


def blend(vs, es, des):
	# to barycentric coords: lambda_i = E_i(p) / E_i(v_opposite_i)
	bc = [e * de for e, de in zip(es, des)]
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
		# 2D cross product: (P - A) x (B - A)
		# = (x - x0) * dy - (y - y0) * dx
		# Positive on the left side of directed edge A->B.
		return (x - self.x0) * self.dy - (y - self.y0) * self.dx
