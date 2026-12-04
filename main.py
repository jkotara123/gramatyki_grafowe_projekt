from p0 import P0
from common import TriMesh, quad_mesh
from draw import trimesh_vis_cp, trimesh_vis_vert


T0 = "T0" # label
T1 = "T1" # label


if __name__ == "__main__":
	g = TriMesh()
	ll, lu, ul, uu = (-2,0), (0,+1), (0,-1), (+2,0)
	g.add_tri(0, [ll, lu, ul])
	g.add_tri(1, [lu, ul, uu])
	g.glue_tris(0, 1, 1, 0)
	trimesh_vis_vert(g)

	g = quad_mesh()
	trimesh_vis_vert(g)
