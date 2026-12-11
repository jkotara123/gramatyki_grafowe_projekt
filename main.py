from common import TriMesh, quad_mesh
from draw import trimesh_vis_vert


if __name__ == "__main__":
	g = TriMesh()
	center = (0,0)
	ll, lu, ul, uu = (-1,-1), (-1,+1), (+1,-1), (+1,+1)
	g = TriMesh()
	# counter-clockwise verts order
	g.add_tri(0, [uu, lu, center], refine_b=1)
	g.add_tri(1, [lu, ll, center], refine_b=2)
	g.add_tri(2, [ll, ul, center], refine_b=1)
	g.add_tri(3, [ul, uu, center], refine_b=2)
	# counter-clockwise & bond 1 to bond 2
	g.glue_tris(0, 1, 1, 2)
	g.glue_tris(1, 1, 2, 2)
	g.glue_tris(2, 1, 3, 2)
	g.glue_tris(3, 1, 0, 2)
	trimesh_vis_vert(g)
