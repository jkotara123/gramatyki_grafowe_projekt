from p0 import P0
from p1 import P1
from p2 import P2
from p3 import P3
from p4 import P4


def _try(rule_cls, g, ts):
    p = rule_cls(g, ts)
    if p.iff():
        p.apply()
        return True
    return False


def refine_triangle(g, t):
    """RefineTriangle(T) zapisane produkcjami P0-P4. """
    # P0 i P1
    _try(P0, g, [t])
    _try(P1, g, [t])

    while True:
        re_bond = g.peak_opposite(t)

        # t zostal juz podzielony
        if not re_bond.break_edge:
            return

        # P4
        if re_bond.boundary:
            if not _try(P4, g, [t]):
                raise RuntimeError(f"P4 nie pasuje dla {t}")
            return

        neigh_t, neigh_b = g.neigh(t, re_bond.b)
        if neigh_t is None:
            raise RuntimeError(f"{t}: RE nie jest brzegowa i nie ma sasiada")

        # P3
        if g.nodes[neigh_t]["bonds"][neigh_b].refine_edge:
            if not _try(P3, g, [t, neigh_t]):
                raise RuntimeError(f"P3 nie pasuje dla {t}, {neigh_t}")
            return

        # jeśli nie p3 i 4 to p2
        _try(P2, g, [t, neigh_t])
        refine_triangle(g, neigh_t)