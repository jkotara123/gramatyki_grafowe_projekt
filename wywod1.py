from copy import deepcopy
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx
from common import TriMesh
from draw import trimesh_vis_cp


def make_group1_mesh():
    left, top, right = (-2, 0), (0, 1.4), (2, 0)
    center, inner, bottom = (0, 0), (0, 0.65), (0, -1.6)
    triangles = {
        'T2': ([left, bottom, center], 1),
        'T3': ([center, bottom, right], 0),
        'T4': ([inner, right, top], 1),
        'T5': ([center, right, inner], 0),
        'T6': ([left, inner, top], 2),
        'T7': ([left, center, inner], 0),
    }
    g = TriMesh()
    edges = {}
    for t, (verts, re) in triangles.items():
        g.add_tri(t, verts)
        for b in g.nodes[t]['bonds']:
            b.refine_edge = b.b == re
            key = frozenset(g.vert_pos(t, b.b))
            if key in edges:
                other, index = edges.pop(key)
                g.glue_tris(t, b.b, other, index)
            else:
                edges[key] = (t, b.b)
    return g


def run_wywod1():
    g = make_group1_mesh()
    steps = [('Stan początkowy', deepcopy(g))]

    def record(rule, labels, graph):
        steps.append((f'{rule}({", ".join(labels)})', deepcopy(graph)))

    if not g.refine('T5', on_step=record):
        raise RuntimeError('Nie można rozpocząć wywodu')
    return g, steps


def draw_mesh(g, ax):
    for t, data in g.nodes(data=True):
        verts = data['verts']
        xs, ys = zip(*verts)
        ax.fill(xs, ys, color='#ffdf91' if data['refine'] else 'white', zorder=0)
        ax.text(sum(xs)/3, sum(ys)/3, t, ha='center', va='center', fontsize=10)
    for t, data in g.nodes(data=True):
        for b in data['bonds']:
            (x0, y0), (x1, y1) = g.vert_pos(t, b.b)
            ax.plot([x0, x1], [y0, y1], color='black', linewidth=0.8, zorder=1)
            if b.refine_edge:
                ax.plot([x0, x1], [y0, y1], color='red', linewidth=1.6, zorder=2)
            if b.break_edge:
                ax.plot([x0, x1], [y0, y1], color='green', linewidth=3, zorder=3)
    ax.set_xlim(-2.2, 2.2)
    ax.set_ylim(-1.8, 1.6)
    ax.set_aspect('equal')
    ax.axis('off')


def visualize(steps):
    output = Path(__file__).resolve().parent / 'wywod1_figures'
    output.mkdir(exist_ok=True)
    for i, (title, g) in enumerate(steps):
        fig, (mesh_ax, cp_ax) = plt.subplots(1, 2, figsize=(18, 8), gridspec_kw={'width_ratios': [1, 2]})
        draw_mesh(g, mesh_ax)
        mesh_ax.set_title('Siatka trójkątna')
        pos = nx.spring_layout(g, seed=42, scale=12)
        trimesh_vis_cp(g, pos=pos, ax=cp_ax)
        cp_ax.set_title('CP-graf')
        fig.suptitle(f'Krok {i}: {title}', fontsize=16)
        fig.text(0.5, 0.03, 'Siatka: czerwony = RE, zielony = BR, żółty = R | CP-graf: zielony bond = BR=1', ha='center')
        fig.subplots_adjust(left=0.03, right=0.97, top=0.88, bottom=0.09, wspace=0.12)
        fig.savefig(output / f'krok_{i}.png', dpi=180)
    plt.show()


if __name__ == '__main__':
    graph, history = run_wywod1()
    for i, (title, state) in enumerate(history):
        print(f'{i}: {title} | liczba trójkątów: {len(state)}')
    visualize(history)
