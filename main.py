import matplotlib.pyplot as plt
from height import load_image, HeightTriMesh
from draw import trimesh_vis_vert_3d


if __name__ == "__main__":
	hm = load_image("height384.png")
	g = HeightTriMesh(hm)
	center = (7,7)
	ll, lu, ul, uu = (0,0), (0,15), (15,0), (15,15)
	# counter-clockwise verts order
	g.add_tri(0, [lu, uu, center], refine_b=1)
	g.add_tri(1, [ll, lu, center], refine_b=2)
	g.add_tri(2, [ul, ll, center], refine_b=1)
	g.add_tri(3, [uu, ul, center], refine_b=2)
	# counter-clockwise & bond 1 to bond 2
	g.glue_tris(0, 1, 1, 2)
	g.glue_tris(1, 1, 2, 2)
	g.glue_tris(2, 1, 3, 2)
	g.glue_tris(3, 1, 0, 2)

	max_iterations = 20

	for i in range(max_iterations):
		trimesh_vis_vert_3d(g, lambda x, y: g.sampler[x, y], explode=0)
		plt.show()

		# Compute error for every triangle currently in the mesh.
		errors = {}
		for t in g.nodes:
			errors[t] = g.error(t)

		if not errors:
			break

		max_error = max(errors.values())
		if max_error <= 0:
			break

		
		if max_error < 200:
			break

		threshold = max_error / 3
		to_refine = [t for t, err in errors.items() if err > threshold]

		if not to_refine:
			break

		# Refine highest-error triangles first; skip any that no longer exist
		# (a previous split in this batch may have consumed them).
		to_refine.sort(key=lambda t: errors[t], reverse=True)
		refined_any = False
		for t in to_refine:
			if t in g:
				g.refine_iterative(t)
				refined_any = True

		if not refined_any:
			break
