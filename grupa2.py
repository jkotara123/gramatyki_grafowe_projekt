from common import TriMesh
from draw import trimesh_vis_vert, trimesh_vis_cp
from driver_gr2 import refine_triangle

def grupa2_mesh() -> TriMesh:
    """Buduje graf z zadania grupy 2 (7 trojkatow T1..T7 wokol wspolnego wierzcholka).

    Wszystkie trojkaty maja wierzcholki podane w kolejnosci przeciwnie do ruchu
    wskazowek zegara (CCW), tak aby krawedz podzialu (czerwona, RE=True) byla
    zawsze na bondzie 0 (verts[0] -> verts[1]), zgodnie z domyslnym zachowaniem
    `TriMesh.add_tri`.
    """
    c = (0.0, 0.0)
    v0 = (0.65, 1.15)    # miedzy T7 i T1 (prawy gorny)
    v1 = (-0.90, 1.20)   # miedzy T1 i T2 (lewy gorny)
    v2 = (-1.30, -0.15)  # miedzy T2 i T3 (lewy)
    v3 = (-0.55, -1.35)  # miedzy T3 i T4 (lewy dolny)
    v4 = (0.95, -1.00)   # miedzy T4 i T5 (prawy dolny)
    v5 = (1.80, 0.20)    # miedzy T5 i T6 (prawy)
    v6 = ((v5[0] + v0[0]) / 2, (v5[1] + v0[1]) / 2)  # miedzy T6 i T7 (srodek V5-V0)

    g = TriMesh()

    # Trojkaty (CCW), bond 0 = czerwona krawedz (refine_edge=True):
    # T1: bond 0 = V1->C (RE, z T2), bond 1 = C->V0 (z T7), bond 2 = V0->V1 (brzeg)
    g.add_tri("T1", [v1, c, v0])
    # T2: bond 0 = C->V1 (RE, z T1), bond 1 = V1->V2 (brzeg), bond 2 = V2->C (z T3)
    g.add_tri("T2", [c, v1, v2])
    # T3: bond 0 = V3->C (RE, z T4), bond 1 = C->V2 (z T2), bond 2 = V2->V3 (brzeg)
    g.add_tri("T3", [v3, c, v2])
    # T4: bond 0 = C->V3 (RE, z T3), bond 1 = V3->V4 (brzeg), bond 2 = V4->C (z T5)
    g.add_tri("T4", [c, v3, v4])
    # T5: bond 0 = V4->V5 (RE, brzeg), bond 1 = V5->C (z T6), bond 2 = C->V4 (z T4)
    g.add_tri("T5", [v4, v5, c])
    # T6: bond 0 = C->V5 (RE, z T5), bond 1 = V5->V6 (brzeg), bond 2 = V6->C (z T7)
    g.add_tri("T6", [c, v5, v6])
    # T7: bond 0 = V0->C (RE, z T1), bond 1 = C->V6 (z T6), bond 2 = V6->V0 (brzeg)
    g.add_tri("T7", [v0, c, v6])

    g.glue_tris("T1", 0, "T2", 0)  # V1--C (obie strony RE=True)
    g.glue_tris("T2", 2, "T3", 1)  # V2--C
    g.glue_tris("T3", 0, "T4", 0)  # V3--C (obie strony RE=True)
    g.glue_tris("T4", 2, "T5", 2)  # V4--C
    g.glue_tris("T5", 1, "T6", 0)  # V5--C (T6 ma RE=True, T5 ma RE=False)
    g.glue_tris("T6", 2, "T7", 1)  # V6--C
    g.glue_tris("T7", 0, "T1", 1)  # V0--C (T7 ma RE=True, T1 ma RE=False)

    return g


if __name__ == "__main__":
    g = grupa2_mesh()
    for t in g.nodes:
        g.assert_tri(t)
    refine_triangle(g, "T7")
    trimesh_vis_vert(g)
    trimesh_vis_cp(g)

