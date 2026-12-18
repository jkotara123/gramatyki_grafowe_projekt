"""Zadanie 2, grupa 1 (przykład 5 z UPELu)."""
from copy import deepcopy
from pathlib import Path
import argparse

import matplotlib.pyplot as plt
import networkx as nx
from common import TriMesh
from draw import trimesh_vis_cp

OUTER = [(2.25, .32), (1.55, 1.8), (-.5, 2.38), (-2.2, 1.45),
         (-3.2, 0), (-2, -1.4), (-.1, -1.85), (2, -1.35)]
TARGETS = ('T0', 'T9', 'T16')


CHILD_NAMES = {
    'T0': ('T8', 'T9'), 'T1': ('T10', 'T11'),
    'T7': ('T13', 'T12'), 'T6': ('T15', 'T14'),
    'T9': ('T17', 'T16'), 'T13': ('T19', 'T18'),
    'T8': ('T20', 'T21'),
    'T16': ('T22', 'T23'), 'T20': ('T24', 'T25'),
}


def make_group1_mesh():
    g = TriMesh()
    for i in range(8):
        t = f'T{i}'
        g.add_tri(t, [(0, 0), OUTER[i], OUTER[(i + 1) % 8]])
        g.nodes[t]['generation'] = 1
        for b in g.nodes[t]['bonds']:
            b.refine_edge = b.b == (2 if i % 2 == 0 else 0)
    for i in range(8):
        g.glue_tris(f'T{i}', 2, f'T{(i + 1) % 8}', 0)
    return g


def run_wywod2():
    g = make_group1_mesh()
    steps = [('Stan początkowy', deepcopy(g))]
    for adaptation, target in enumerate(TARGETS, 1):
        names = {t: t for t in g}
        previous = set(g)

        def record(rule, labels, graph):
            nonlocal previous
            title = f'Adaptacja {adaptation}: {rule}({", ".join(names[t] for t in labels)})'
            if rule in ('P3', 'P4'):
                for parent in labels:
                    child = f'{parent}_1'
                    while child in previous:
                        child += '_1'
                    assert child in graph and child not in previous
                    old_name, new_name = CHILD_NAMES[names[parent]]
                    names[parent], names[child] = old_name, new_name
                    generation = graph.nodes[parent]['generation'] + 1
                    graph.nodes[parent]['generation'] = generation
                    graph.nodes[child]['generation'] = generation
            previous = set(graph)
            state = nx.relabel_nodes(deepcopy(graph), names, copy=False)
            steps.append((title, state))

        if not g.refine(target, on_step=record):
            raise RuntimeError(f'Nie można rozpocząć adaptacji {target}')
        g = nx.relabel_nodes(g, names, copy=False)
        assert not g.compat_stack
    return g, steps


def draw_mesh(g, ax):
    for t, data in g.nodes(data=True):
        verts = data['verts']
        xs, ys = zip(*verts)
        cx, cy = sum(xs)/3, sum(ys)/3
        ax.fill(xs, ys, color='#ffdf91' if data['refine'] else 'white', zorder=0)
        ax.plot([*xs, xs[0]], [*ys, ys[0]], color='#222', linewidth=.8, zorder=1)
        for b in data['bonds']:
            if not (b.refine_edge or b.break_edge):
                continue
            a, c = g.vert_pos(t, b.b)
            a = (.95*a[0]+.05*cx, .95*a[1]+.05*cy)
            c = (.95*c[0]+.05*cx, .95*c[1]+.05*cy)
            ax.plot([a[0], c[0]], [a[1], c[1]],
                    color='#18813b' if b.break_edge else '#d62728',
                    linewidth=2.2, solid_capstyle='round', zorder=2)
        ax.text(cx, cy, f"{t}\ng={data['generation']}", ha='center',
                va='center', fontsize=9, linespacing=1.0, zorder=3)
    ax.set_xlim(-3.4, 2.45)
    ax.set_ylim(-2.05, 2.58)
    ax.set_aspect('equal')
    ax.axis('off')


def visualize(steps, show=False):
    output = Path(__file__).resolve().parent / 'wywod2_figures'
    output.mkdir(exist_ok=True)
    for i, (title, g) in enumerate(steps):
        fig, ax = plt.subplots(figsize=(7, 5.3))
        draw_mesh(g, ax)
        fig.suptitle(f'Krok {i}: {title}', fontsize=13)
        fig.subplots_adjust(left=.02, right=.98, bottom=.08, top=.92)
        fig.text(.5, .035, 'Czerwony = RE | zielony = BR | żółty = R | g = generacja',
                 ha='center', fontsize=9)
        fig.savefig(output / f'krok_{i:02}.png', dpi=180)
        if not show:
            plt.close(fig)

        fig, ax = plt.subplots(figsize=(17, 13))
        pos = nx.spring_layout(g, seed=42, scale=21)
        trimesh_vis_cp(g, pos=pos, ax=ax, node_radius=1.2, fontsize=8, label_offset=1.25)
        ax.set_title(f'Krok {i}: {title} | CP-graf', fontsize=15, pad=24)
        fig.savefig(output / f'cp_{i:02}.png', dpi=160, bbox_inches='tight')
        plt.close(fig)
    if show:
        plt.show()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--show', action='store_true', help='Pokaż okna siatek')
    args = parser.parse_args()
    graph, history = run_wywod2()
    for i, (title, state) in enumerate(history):
        print(f'{i:2}: {title} | liczba trójkątów: {len(state)}')
    visualize(history, args.show)
