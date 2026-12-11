from common import norm
import matplotlib.pyplot as plt
import matplotlib.patches as pat
import matplotlib.collections as pcl
import networkx as nx
import math

def trimesh_vis_cp(g, pos=None, node_radius=1.0, bond_radius=0.2, ax=None):
	node_style = {
		"edgecolor": "#000", "facecolor": "#fff"
	}
	bond_style = {
		"edgecolor": "#000", "facecolor": "#f22"
	}
	edge_style = {
		"edgecolor": "#000", "width": 0.5
	}
	if pos is None:
		pos = nx.spring_layout(g, seed=42, scale=4)
	
	own_figure = ax is None

	if own_figure:
		fig, ax = plt.subplots(figsize=(10, 7))
		
	def text(x, y, text):
		ax.text(
			x, y, text,
			horizontalalignment='center',
			verticalalignment='center',
			fontsize=9
		)

	for t, tri in g.nodes(data=True):
		x, y = pos[t]
		ax.add_patch(pat.Circle((x, y), node_radius, **node_style))
		refine = int(tri["refine"])
		text(x, y, f"{t}\nR={refine}")
	
	bond_pos = {}

	for t, tri in g.nodes(data=True):
		x, y = pos[t]

		for bond in tri["bonds"]:
			angle = math.pi / 2 + 2 * math.pi * bond.b / 3

			bx = x + node_radius * math.cos(angle)
			by = y + node_radius * math.sin(angle)

			bond_pos[t, bond.b] = (bx, by)

			style = bond_style.copy()

			if bond.break_edge:
				style["facecolor"] = "limegreen"

			ax.add_patch(
				pat.Circle((bx, by), bond_radius, **style)
			)

			text(bx, by, str(bond.b))

			distance = node_radius + bond_radius + 0.65

			text(
				x + distance * math.cos(angle),
				y + distance * math.sin(angle),
				f"RE={int(bond.refine_edge)}\n"
				f"B={int(bond.boundary)}\n"
				f"BR={int(bond.break_edge)}"
			)

	seen = set()

	for t0, t1, edge in g.edges(data=True):
		a = (t0, edge["from_bond"])
		b = (t1, edge["to_bond"])

		pair = frozenset((a, b))

		if pair in seen:
			continue

		seen.add(pair)

		x0, y0 = bond_pos[a]
		x1, y1 = bond_pos[b]

		ax.plot([x0, x1], [y0, y1], color="black", zorder=0)


	extent = node_radius + bond_radius + 1.0

	xs, ys = zip(*(pos[t] for t in g.nodes))

	ax.set_xlim(min(xs) - extent, max(xs) + extent)
	ax.set_ylim(min(ys) - extent, max(ys) + extent)

	ax.set_aspect("equal", adjustable="box")
	ax.set_anchor("C")
	ax.set_axis_off()

	if own_figure:
		plt.show()

	return ax


def trimesh_vis_vert(g, ax=None, explode=0.1):
	base_style = {
		"edgecolor": "#000", "facecolor": "#fff"
	}
	edge_style = {
		"edgecolor": "#000", "width": 0.5
	}
	
	own_figure = ax is None

	if own_figure:
		fig, ax = plt.subplots(figsize=(10, 7))
		
	def text(x, y, text):
		ax.text(
			x, y, text,
			horizontalalignment='center',
			verticalalignment='center',
			fontsize=9
		)

	def center(verts):
		xa, ya = 0, 0
		for vert in verts:
			x, y = vert
			xa += x
			ya += y
		
		n = len(verts)
		assert n > 0
		return xa / n, ya / n

	def lerp(a, b, w):
		ax, ay = a
		bx, by = b
		return (ax * (1 - w) + bx * w, ay * (1 - w) + by * w)

	for t, tri in g.nodes(data=True):
		verts = tri["verts"]
		c = center(verts)
		for b, bond in enumerate(tri["bonds"]):
			style = dict(base_style)
			if bond.refine_edge:
				style["edgecolor"] = "#f00"
			v1, v2 = g.vert_pos(t, b)
			vp = (lerp(v1, c, explode), lerp(v2, c, explode))
			ax.add_patch(pat.Polygon(vp, **style))
		x, y = c
		text(x, y, f"{t}")

	# xs, ys = zip(*(pos[t] for t in g.nodes))

	ax.set_xlim(-2, +2)
	ax.set_ylim(-2, +2)

	ax.set_aspect("equal", adjustable="box")
	ax.set_anchor("C")
	ax.set_axis_off()

	if own_figure:
		plt.show()

	return ax
