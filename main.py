import matplotlib.pyplot as plt
from height import load_image, HeightTriMesh
from draw import trimesh_vis_vert_3d, visualize_refinements


if __name__ == "__main__":
	hm = load_image("height384.png")
	g = HeightTriMesh(hm)
	N = 384
	center = (N/2,N/2)
	ll, lu, ul, uu = (0,0), (0,N), (N,0), (N,N)
	# counter-clockwise verts order
	g.add_tri(0, [lu, uu, center], refine_b=1)
	g.add_tri(1, [ll, lu, center], refine_b=2)
	g.add_tri(2, [ul, ll, center], refine_b=1)
	g.add_tri(3, [uu, ul, center], refine_b=2)
	# counter-clockwise & bond 1 to bond 2
	g.glue_tris(0, 2, 1, 1)
	g.glue_tris(1, 2, 2, 1)
	g.glue_tris(2, 2, 3, 1)
	g.glue_tris(3, 2, 0, 1)

	max_iterations = 8

	for i in range(max_iterations):
		print(f"-- {i} --")
		errors = {}
		for t in g.nodes:
			errors[t] = g.error(t)

		error_thres = 0
		for e in errors.values():
			if e > error_thres:
				error_thres = e

		if error_thres < 200:
			break

		error_thres /= 3
		for t, e in errors.items():
			if e > error_thres:
				g.refine_iterative(t)
	
	trimesh_vis_vert_3d(g, lambda x, y: g.sampler[x, y], explode=0)
	plt.show()
	# visualize_refinements(g, [0, "0_1", "0_1_1", "0_1_1"])
