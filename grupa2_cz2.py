from common import TriMesh
from draw import trimesh_vis_vert, trimesh_vis_cp
from driver_gr2 import refine_triangle


def grupa2_cz2_mesh() -> TriMesh:
    """Buduje graf z zadania grupy 2 cz. 2 (6 trojkatow T0..T5 wokol wspolnego wierzcholka).

    Wszystkie trojkaty maja wierzcholki podane w kolejnosci przeciwnie do ruchu
    wskazowek zegara (CCW), tak aby krawedz podzialu (czerwona, RE=True) byla
    zawsze na bondzie 0 (verts[0] -> verts[1]).
    """
    c = (0.0, 0.0)
    v0 = (1.60, 0.60)    # miedzy T5 i T0 (prawy gorny)
    v1 = (0.50, 1.75)    # miedzy T0 i T1 (gorny)
    v2 = (-1.05, 1.15)   # miedzy T1 i T2 (lewy gorny)
    v3 = (-1.60, -0.40)  # miedzy T2 i T3 (lewy)
    v4 = (-0.20, -1.45)  # miedzy T3 i T4 (dolny)
    v5 = (1.45, -1.05)   # miedzy T4 i T5 (prawy dolny)

    g = TriMesh()

    # Trojkaty (CCW), bond 0 = czerwona krawedz (refine_edge=True):
    # T0: bond 0 = V0->V1 (RE, brzeg), bond 1 = V1->C (z T1), bond 2 = C->V0 (z T5)
    g.add_tri("T0", [v0, v1, c])
    # T1: bond 0 = V2->C (RE, z T2), bond 1 = C->V1 (z T0), bond 2 = V1->V2 (brzeg)
    g.add_tri("T1", [v2, c, v1])
    # T2: bond 0 = C->V2 (RE, z T1), bond 1 = V2->V3 (brzeg), bond 2 = V3->C (z T3)
    g.add_tri("T2", [c, v2, v3])
    # T3: bond 0 = V4->C (RE, z T4), bond 1 = C->V3 (z T2), bond 2 = V3->V4 (brzeg)
    g.add_tri("T3", [v4, c, v3])
    # T4: bond 0 = C->V4 (RE, z T3), bond 1 = V4->V5 (brzeg), bond 2 = V5->C (z T5)
    g.add_tri("T4", [c, v4, v5])
    # T5: bond 0 = V5->V0 (RE, brzeg), bond 1 = V0->C (z T0), bond 2 = C->V5 (z T4)
    g.add_tri("T5", [v5, v0, c])

    # Polaczenia miedzy sasiadujacymi trojkatami (wokol wierzcholka C):
    g.glue_tris("T0", 1, "T1", 1)  # V1--C
    g.glue_tris("T1", 0, "T2", 0)  # V2--C (obie strony RE=True)
    g.glue_tris("T2", 2, "T3", 1)  # V3--C
    g.glue_tris("T3", 0, "T4", 0)  # V4--C (obie strony RE=True)
    g.glue_tris("T4", 2, "T5", 2)  # V5--C
    g.glue_tris("T5", 1, "T0", 2)  # V0--C

    return g


if __name__ == "__main__":
    g = grupa2_cz2_mesh()
    for t in g.nodes:
        g.assert_tri(t)
    refine_triangle(g, "T0")
    trimesh_vis_vert(g)
    trimesh_vis_cp(g)
