from copy import deepcopy
from pathlib import Path

import matplotlib.pyplot as plt
from common import TriMesh
from draw import trimesh_vis_cp, trimesh_vis_vert
from p3 import P3


# Wspolna pionowa krawedz S -- N dzielaca romb na lewy i prawy trojkat (CCW)
S = (0.0, -1.5)
N = (0.0, 1.5)
W = (-1.5, 0.0)
E = (1.5, 0.0)


def centroid_pos(g: TriMesh, scale: float = 8.0) -> dict:
    """Wylicza pozycje wezlow CP-grafu automatycznie ze srodkow ciezkosci trojkatow."""
    pos = {}
    for t, data in g.nodes(data=True):
        verts = data['verts']
        cx = sum(v[0] for v in verts) / len(verts)
        cy = sum(v[1] for v in verts) / len(verts)
        pos[t] = (cx * scale, cy * scale)
    return pos


def make_valid_p3_graph(br_on_t0=True) -> TriMesh:
    g = TriMesh()
    if br_on_t0:
        g.add_tri('T0', [S, N, W])  # lewy trojkat (BR=1), bond 0: S->N
        g.add_tri('T1', [N, S, E])  # prawy trojkat (BR=0), bond 0: N->S
        g.glue_tris('T0', 0, 'T1', 0)
        g.nodes['T0']['bonds'][0].break_edge = True
    else:
        g.add_tri('T1', [S, N, W])  # lewy trojkat (BR=1), bond 0: S->N
        g.add_tri('T0', [N, S, E])  # prawy trojkat (BR=0), bond 0: N->S
        g.glue_tris('T0', 0, 'T1', 0)
        g.nodes['T1']['bonds'][0].break_edge = True
    return g


def make_embedded_graph() -> TriMesh:
    g = make_valid_p3_graph(br_on_t0=False)
    # 4 sasiednie trojkaty uzupelniajace romb do kwadratu [-1.5, 1.5]^2 + dalszy E_FAR
    g.add_tri('E2', [N, (-1.5, 1.5), W])       # bond 2: W->N (do T1 bond 1: N->W)
    g.add_tri('E3', [W, (-1.5, -1.5), S])      # bond 2: S->W (do T1 bond 2: W->S)
    g.add_tri('E0', [S, (1.5, -1.5), E])       # bond 2: E->S (do T0 bond 1: S->E)
    g.add_tri('E1', [E, (1.5, 1.5), N])        # bond 2: N->E (do T0 bond 2: E->N)
    g.add_tri('E_FAR', [(3.0, -0.75), E, (1.5, -1.5)])  # bond 1: E->SE (do E0 bond 1: SE->E)

    g.glue_tris('T0', 1, 'E0', 2)
    g.glue_tris('T0', 2, 'E1', 2)
    g.glue_tris('T1', 1, 'E2', 2)
    g.glue_tris('T1', 2, 'E3', 2)
    g.glue_tris('E0', 1, 'E_FAR', 1)
    g.nodes['E_FAR']['refine'] = True
    return g


def _fit_vert_axes(axes, graphs, pad=0.35):
    xs = [v[0] for g in graphs for _, d in g.nodes(data=True) for v in d['verts']]
    ys = [v[1] for g in graphs for _, d in g.nodes(data=True) for v in d['verts']]
    for ax in axes:
        ax.set_xlim(min(xs) - pad, max(xs) + pad)
        ax.set_ylim(min(ys) - pad, max(ys) + pad)


def visualize(
    g,
    ts,
    number,
    title,
    expected,
    cp_scale=8.0,
    figsize=(16, 11),
):
    before = deepcopy(g)
    rule = P3(g, ts)
    applicable = rule.iff()
    applied = rule.apply()
    assert applicable is expected and applied is expected

    pos_before = centroid_pos(before, scale=cp_scale)
    pos_after = centroid_pos(g, scale=cp_scale)

    fig, axes = plt.subplots(
        2,
        2,
        figsize=figsize,
        gridspec_kw={'height_ratios': [1.45, 1.0]},
    )

    trimesh_vis_cp(before, pos=pos_before, ax=axes[0, 0])
    trimesh_vis_cp(g, pos=pos_after, ax=axes[0, 1])
    axes[0, 0].set_title('Przed P3 (CP-graf)', pad=14)
    axes[0, 1].set_title('Po P3 (CP-graf)' if applied else 'Po próbie zastosowania P3 (CP-graf)', pad=14)

    for getter, setter in [('get_xlim', 'set_xlim'), ('get_ylim', 'set_ylim')]:
        limits = [getattr(ax, getter)() for ax in axes[0]]
        bounds = min(x[0] for x in limits), max(x[1] for x in limits)
        for ax in axes[0]:
            getattr(ax, setter)(bounds)

    trimesh_vis_vert(before, ax=axes[1, 0])
    trimesh_vis_vert(g, ax=axes[1, 1])
    _fit_vert_axes(axes[1], (before, g))
    axes[1, 0].set_title('Przed P3 (siatka trójkątów)', pad=10)
    axes[1, 1].set_title('Po P3 (siatka trójkątów)' if applied else 'Po próbie zastosowania P3 (siatka)', pad=10)

    fig.suptitle(f'Test {number} — {title}', fontsize=16)
    result = 'Produkcja zastosowana' if applied else 'Produkcja odrzucona'
    fig.text(
        0.5,
        0.025,
        f'{result} | CP-graf: zielony BR=1, czerwony BR=0 | Siatka: czerwona krawędź RE=1',
        ha='center',
        color='black',
        fontsize=11,
    )
    fig.subplots_adjust(left=0.03, right=0.97, bottom=0.07, top=0.90, wspace=0.10, hspace=0.18)

    output = Path(__file__).resolve().parent / 'p3_figures'
    output.mkdir(exist_ok=True)
    fig.savefig(output / f'test_{number}.png', dpi=200)


def main():
    # Test 1: izomorficzna lewa strona + zachowanie atrybutow B
    g1 = make_valid_p3_graph(br_on_t0=True)
    g1.nodes['T0']['bonds'][1].boundary = True
    g1.nodes['T0']['bonds'][2].boundary = False
    g1.nodes['T1']['bonds'][1].boundary = False
    g1.nodes['T1']['bonds'][2].boundary = True
    visualize(
        g1,
        ['T0', 'T1'],
        1,
        'Poprawne zastosowanie P3 (zachowanie atrybutów B)',
        True,
    )

    # Test 2: wiele BR=1 na jednym wierzcholku i zachowanie zewnetrznego BR
    g2 = make_valid_p3_graph(br_on_t0=True)
    g2.nodes['T0']['bonds'][1].break_edge = True
    g2.nodes['T0']['bonds'][2].break_edge = False
    visualize(
        g2,
        ['T0', 'T1'],
        2,
        'Wiele BR=1 na jednym trójkącie (zachowanie zewnętrznego BR)',
        True,
    )

    # Test 3: odrzucenie — oba trojkaty maja BR=1 (drugi na zewnetrznym bondzie)
    g3 = make_valid_p3_graph(br_on_t0=True)
    g3.nodes['T1']['bonds'][1].break_edge = True
    visualize(
        g3,
        ['T0', 'T1'],
        3,
        'Odrzucenie P3 — oba trójkąty mają BR=1',
        False,
    )

    # Test 4: odrzucenie — niezgodne RE na wspolnej krawedzi
    g4 = TriMesh()
    g4.add_tri('T0', [S, N, W])  # bond 0: S->N (RE=1, BR=1)
    g4.add_tri('T1', [E, N, S])  # bond 0: E->N (RE=1), bond 1: N->S (RE=0)
    g4.nodes['T0']['bonds'][0].break_edge = True
    g4.glue_tris('T0', 0, 'T1', 1)
    visualize(
        g4,
        ['T0', 'T1'],
        4,
        'Odrzucenie P3 — niezgodne RE na wspólnej krawędzi',
        False,
    )

    # Test 5: osadzenie w wiekszym grafie (BR na T1, zamieniona kolejnosc [T0, T1])
    visualize(
        make_embedded_graph(),
        ['T0', 'T1'],
        5,
        'Zachowanie osadzenia w większym grafie',
        True,
        cp_scale=7.5,
        figsize=(24, 14),
    )

    # Test 6: break_edge w prawym wierzcholku (T1 po prawej ma BR=1, T0 po lewej ma BR=0)
    g6 = TriMesh()
    g6.add_tri('T0', [S, N, W])  # lewy trojkat (BR=0), bond 0: S->N
    g6.add_tri('T1', [N, S, E])  # prawy trojkat (BR=1), bond 0: N->S
    g6.glue_tris('T0', 0, 'T1', 0)
    g6.nodes['T1']['bonds'][0].break_edge = True
    g6.nodes['T0']['bonds'][1].boundary = True
    g6.nodes['T0']['bonds'][2].boundary = False
    g6.nodes['T1']['bonds'][1].boundary = True
    g6.nodes['T1']['bonds'][2].boundary = False
    visualize(
        g6,
        ['T0', 'T1'],
        6,
        'Poprawne zastosowanie P3 (BR=1 w prawym trójkącie)',
        True,
    )
    trimesh_vis_vert(g6)

    plt.show()


if __name__ == '__main__':
    main()
