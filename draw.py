from copy import deepcopy
from common import norm
import matplotlib.pyplot as plt
import matplotlib.patches as pat
import matplotlib.collections as pcl
from matplotlib.widgets import Button, Slider
import networkx as nx
import math

def trimesh_vis_cp(g, pos=None, node_radius=1.0, bond_radius=0.2, ax=None, current=None):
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
		style = dict(node_style, facecolor="#ffdb70") if t == current else node_style
		ax.add_patch(pat.Circle((x, y), node_radius, **style))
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

	if pos:
		xs, ys = zip(*pos.values())
		ax.set_xlim(min(xs) - extent, max(xs) + extent)
		ax.set_ylim(min(ys) - extent, max(ys) + extent)

	ax.set_aspect("equal", adjustable="box")
	ax.set_anchor("C")
	ax.set_axis_off()

	if own_figure:
		plt.show()

	return ax


def trimesh_vis_vert(g, ax=None, explode=0.1, labels=True, current=None):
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
		if t == current:
			ax.add_patch(pat.Polygon([lerp(v, c, explode) for v in verts], facecolor="#ffdb70"))
		for b, bond in enumerate(tri["bonds"]):
			style = dict(base_style)
			if bond.break_edge:
				style["edgecolor"] = "forestgreen"
				style["linewidth"] = 2.5
			elif bond.refine_edge:
				style["edgecolor"] = "#f00"
			v1, v2 = g.vert_pos(t, b)
			vp = (lerp(v1, c, explode), lerp(v2, c, explode))
			ax.add_patch(pat.Polygon(vp, **style))
		x, y = c
		if labels:
			text(x, y, f"{t}")

	points = [point for _, tri in g.nodes(data=True) for point in tri["verts"]]
	if points:
		xs, ys = zip(*points)
		pad = 0.1 * (max(max(xs) - min(xs), max(ys) - min(ys)) or 1)
		ax.set_xlim(min(xs) - pad, max(xs) + pad)
		ax.set_ylim(min(ys) - pad, max(ys) + pad)

	ax.set_aspect("equal", adjustable="box")
	ax.set_anchor("C")
	ax.set_axis_off()

	if own_figure:
		plt.show()

	return ax


def trimesh_vis_vert_3d(g, height_func, ax=None, explode=0.1):
	"""Draw the triangle mesh as a 3D surface using plot_trisurf.

	height_func: callable (x, y) -> float giving the z value at each vertex.
	yaw: azimuthal view angle in degrees (passed to ax.view_init).
	elev: elevation view angle in degrees.
	yaw_slider: if True and own_figure, attach a Slider widget below the
		plot to interactively control yaw in 15-degree increments.
	"""
	own_figure = ax is None

	if own_figure:
		fig = plt.figure(figsize=(10, 7))
		ax = fig.add_subplot(111, projection="3d")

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
		ax_, ay = a
		bx, by = b
		return (ax_ * (1 - w) + bx * w, ay * (1 - w) + by * w)

	# Collect unique vertices and build triangle connectivity.
	vert_index = {}
	verts_x, verts_y, verts_z = [], [], []
	triangles = []

	for t, tri in g.nodes(data=True):
		c = center(tri["verts"])
		idxs = []
		for v in tri["verts"]:
			# Apply explode offset toward the triangle center.
			vx, vy = lerp(v, c, explode)
			key = (vx, vy)
			if key not in vert_index:
				vert_index[key] = len(verts_x)
				verts_x.append(vx)
				verts_y.append(vy)
				verts_z.append(height_func(vx, vy))
			idxs.append(vert_index[key])
		triangles.append(idxs)

	if triangles:
		ax.plot_trisurf(
			verts_x, verts_y, verts_z,
			triangles=triangles,
			cmap="viridis",
			edgecolor="#000",
			linewidth=0.3,
			alpha=0.9,
		)

	# Overlay styled edges (break_edge / refine_edge) as 3D lines.
	for t, tri in g.nodes(data=True):
		c = center(tri["verts"])
		for b, bond in enumerate(tri["bonds"]):
			if not (bond.break_edge or bond.refine_edge):
				continue
			v1, v2 = g.vert_pos(t, b)
			p1 = lerp(v1, c, explode)
			p2 = lerp(v2, c, explode)
			z1 = height_func(*p1)
			z2 = height_func(*p2)
			if bond.break_edge:
				color, lw = "forestgreen", 2.5
			else:
				color, lw = "#f00", 1.5
			ax.plot(
				[p1[0], p2[0]], [p1[1], p2[1]], [z1, z2],
				color=color, linewidth=lw,
			)

	if own_figure:
		plt.show()

	return ax


def visualize_refinement(g, start, *, show=True):
	"""Play back stack visits and rule applications without modifying g."""
	working = deepcopy(g)
	frames = []

	def record(current, message):
		frames.append((deepcopy(working), current, message))

	working.refine_iterative(start, on_step=record)
	# Use positions from the final graph so existing vertices do not jump around.
	pos = nx.spring_layout(working, seed=42, scale=max(4, len(working) ** 0.5 * 2))
	fig, (mesh_ax, graph_ax) = plt.subplots(1, 2, figsize=(13, 7))
	fig.subplots_adjust(bottom=0.16, top=0.86)
	previous = Button(fig.add_axes([0.34, 0.04, 0.14, 0.06]), "Previous")
	following = Button(fig.add_axes([0.52, 0.04, 0.14, 0.06]), "Next")
	title = fig.suptitle("")
	index = 0

	def render():
		mesh, current, message = frames[index]
		mesh_ax.clear()
		graph_ax.clear()
		trimesh_vis_vert(mesh, ax=mesh_ax, current=current)
		trimesh_vis_cp(mesh, pos=pos, ax=graph_ax, current=current)
		mesh_ax.set_title("Triangle mesh")
		graph_ax.set_title("CP graph")
		title.set_text(f"Step {index + 1} of {len(frames)} · Vertex {current}\n{message}")
		for button, enabled in ((previous, index > 0), (following, index < len(frames) - 1)):
			button.set_active(enabled)
			button.label.set_color("black" if enabled else "0.55")
		fig.canvas.draw_idle()

	def move(offset):
		nonlocal index
		target = index + offset
		if 0 <= target < len(frames):
			index = target
			render()

	def on_key(event):
		if event.key in ("left", "right"):
			move(-1 if event.key == "left" else 1)

	previous.on_clicked(lambda event: move(-1))
	following.on_clicked(lambda event: move(1))
	fig.canvas.mpl_connect("key_press_event", on_key)
	render()
	if show:
		plt.show()
	return fig

def visualize_refinements(g, start_list, *, show=True):
	"""Play back stack visits and rule applications without modifying g."""
	working = deepcopy(g)
	frames = []

	for i, start in enumerate(start_list):
		def record(current, message):
			frames.append((deepcopy(working), current, f"Adaptacja {i+1}: " + message))

		working.refine_iterative(start, on_step=record)
		# Use positions from the final graph so existing vertices do not jump around.
	pos = nx.spring_layout(working, seed=42, scale=max(4, len(working) ** 0.5 * 2))
	fig, (mesh_ax, graph_ax) = plt.subplots(1, 2, figsize=(13, 7))
	fig.subplots_adjust(bottom=0.16, top=0.86)
	previous = Button(fig.add_axes([0.34, 0.04, 0.14, 0.06]), "Previous")
	following = Button(fig.add_axes([0.52, 0.04, 0.14, 0.06]), "Next")
	title = fig.suptitle("")
	index = 0

	def render():
		mesh, current, message = frames[index]
		mesh_ax.clear()
		graph_ax.clear()
		trimesh_vis_vert(mesh, ax=mesh_ax, current=current)
		trimesh_vis_cp(mesh, pos=pos, ax=graph_ax, current=current)
		mesh_ax.set_title("Triangle mesh")
		graph_ax.set_title("CP graph")
		title.set_text(f"Step {index + 1} of {len(frames)} · Vertex {current}\n{message}")
		for button, enabled in ((previous, index > 0), (following, index < len(frames) - 1)):
			button.set_active(enabled)
			button.label.set_color("black" if enabled else "0.55")
		fig.canvas.draw_idle()

	def move(offset):
		nonlocal index
		target = index + offset
		if 0 <= target < len(frames):
			index = target
			render()

	def on_key(event):
		if event.key in ("left", "right"):
			move(-1 if event.key == "left" else 1)

	previous.on_clicked(lambda event: move(-1))
	following.on_clicked(lambda event: move(1))
	fig.canvas.mpl_connect("key_press_event", on_key)
	render()
	if show:
		plt.show()
	return fig

