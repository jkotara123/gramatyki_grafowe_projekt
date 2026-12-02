from copy import deepcopy
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx
from common import TriMesh
from p1 import P1
from draw import trimesh_vis_cp


def make_graph():
    g = TriMesh()
    g.add_tri('T0', [(0, 0), (2, 0), (0, 2)])
    g.nodes['T0']['refine'] = True
    for bond in g.nodes['T0']['bonds']:
        bond.boundary = True
    return g


def make_larger_graph():
    g = make_graph()
    neighbors = [
        [(2, 0), (0, 0), (1, -2)],
        [(0, 2), (2, 0), (2, 2)],
        [(0, 0), (0, 2), (-2, 1)],
    ]
    for i, verts in enumerate(neighbors):
        t = f'T{i + 1}'
        g.add_tri(t, verts)
        for bond in g.nodes[t]['bonds']:
            bond.boundary = True
        g.glue_tris('T0', i, t, 0)
        g.nodes['T0']['bonds'][i].boundary = False
        g.nodes[t]['bonds'][0].boundary = False
    g.nodes['T1']['refine'] = True
    return g


def visualize(g, number, title, expected, pos=None):
    before = deepcopy(g)
    rule = P1(g, ['T0'])
    applicable = rule.iff()
    applied = rule.apply()
    assert applicable is expected and applied is expected

    if pos is None:
        pos = nx.spring_layout(before, seed=42, scale=4)

    fig, axes = plt.subplots(1, 2, figsize=(15, 7))
    trimesh_vis_cp(before, pos=pos, ax=axes[0])
    trimesh_vis_cp(g, pos=pos, ax=axes[1])
    axes[0].set_title('Przed P1', pad=16)
    axes[1].set_title('Po P1' if applied else 'Po próbie zastosowania P1', pad=16)
    # Identical framing makes changes easier to compare.
    for getter, setter in [('get_xlim', 'set_xlim'), ('get_ylim', 'set_ylim')]:
        limits = [getattr(ax, getter)() for ax in axes]
        bounds = min(x[0] for x in limits), max(x[1] for x in limits)
        for ax in axes:
            getattr(ax, setter)(bounds)
    fig.suptitle(f'Test {number} — {title}', fontsize=16)
    result = 'Produkcja zastosowana' if applied else 'Produkcja odrzucona'
    fig.text(0.5, 0.045, f'{result} | Zielony: BR=1, czerwony: BR=0',
             ha='center', color='black', fontsize=11)
    fig.subplots_adjust(left=0.04, right=0.96, bottom=0.12, top=0.80, wspace=0.16)
    output = Path(__file__).resolve().parent / 'p1_figures'
    output.mkdir(exist_ok=True)
    fig.savefig(output / f'test_{number}.png', dpi=200)


def main():
    visualize(make_graph(), 1, 'Poprawne zastosowanie P1', True)

    g = make_graph()
    g.nodes['T0']['refine'] = False
    visualize(g, 2, 'Niespełniony warunek R=1', False)

    g = make_graph()
    g.nodes['T0']['bonds'][0].break_edge = True
    visualize(g, 3, 'Bond już oznaczony do złamania', False)

    pos = {'T0': (0, 0), 'T1': (0, 4), 'T2': (-3.46, -2), 'T3': (3.46, -2)}
    visualize(make_larger_graph(), 4, 'Zachowanie osadzenia w większym grafie', True, pos)
    plt.show()


if __name__ == '__main__':
    main()
