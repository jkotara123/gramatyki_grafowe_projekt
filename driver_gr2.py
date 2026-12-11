from pathlib import Path

import matplotlib.pyplot as plt
from p0 import P0
from p1 import P1
from p3 import P3
from p4 import P4
from draw import trimesh_vis_vert, trimesh_vis_cp


def _try(rule_cls, g, ts):
    p = rule_cls(g, ts)
    if p.iff():
        p.apply()
        return True
    return False


def _centroid_pos(g, scale=11.0):
    pos = {}
    for t, data in g.nodes(data=True):
        verts = data["verts"]
        cx = sum(v[0] for v in verts) / len(verts)
        cy = sum(v[1] for v in verts) / len(verts)
        pos[t] = (cx * scale, cy * scale)
    return pos


def _save_step(g, step_idx, title, out_dir, show):
    fig, (ax_vert, ax_cp) = plt.subplots(1, 2, figsize=(15, 7))
    trimesh_vis_vert(g, ax=ax_vert)
    ax_vert.set_title("Siatka trójkątów", pad=12)
    trimesh_vis_cp(g, pos=_centroid_pos(g), ax=ax_cp)
    ax_cp.set_title("CP-graf", pad=16)
    fig.suptitle(f"{step_idx}. {title}", fontsize=14)
    fig.tight_layout(rect=[0, 0, 1, 0.94])

    if out_dir:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        fig.savefig(out / f"step_{step_idx}.png", dpi=150)

    if show:
        plt.show()
    else:
        plt.close(fig)


def refine_triangle(g, t, out_dir=None, show=False, _step=None):
    """RefineTriangle(T) zgodne z pseudokodem (Wariant 2 — bez zmiany P0).

    Po kazdym kroku zapisuje osobny plik `step_0.png`, `step_1.png`, ...
    w katalogu `out_dir` (domyslnie `refine_<t>_steps`).
    """
    if _step is None:
        _step = [0]
        if out_dir is None:
            out_dir = f"refine_{t}_steps"
        _save_step(g, _step[0], "Stan początkowy", out_dir, show)

    while not g.compat_divisible(t):
        re_bond = g.peak_opposite(t)
        if re_bond is None:
            raise RuntimeError(f"{t}: brak krawedzi podzialu (RE=True)")
        neigh_t, _ = g.neigh(t, re_bond.b)
        if neigh_t is None:
            raise RuntimeError(f"{t}: RE nie jest brzegowa i nie ma sasiada")
        refine_triangle(g, neigh_t, out_dir=out_dir, show=show, _step=_step)

    _try(P0, g, [t])
    label = f"Po P0(['{t}'])"
    _step[0] += 1
    _save_step(g, _step[0], label, out_dir, show)

    if not _try(P1, g, [t]):
        raise RuntimeError(f"P1 nie pasuje dla {t}")
        
    label = f"Po P1(['{t}'])"
    _step[0] += 1
    _save_step(g, _step[0], label, out_dir, show)

    re_bond = g.peak_opposite(t)
    if re_bond.boundary:
        if not _try(P4, g, [t]):
            raise RuntimeError(f"P4 nie pasuje dla {t}")
        label = f"Po P4(['{t}'])"
    else:
        neigh_t, _ = g.neigh(t, re_bond.b)
        if neigh_t is None:
            raise RuntimeError(f"{t}: RE nie jest brzegowa i nie ma sasiada")
        if not _try(P3, g, [t, neigh_t]):
            raise RuntimeError(f"P3 nie pasuje dla {t}, {neigh_t}")
        label = f"Po P3(['{t}', '{neigh_t}'])"

    _step[0] += 1
    _save_step(g, _step[0], label, out_dir, show)

