from base import Rule


class P2(Rule):
    def _valid_tri(self, t):
        if t not in self.g:
            return False
        bonds = self.g.nodes[t].get("bonds", [])
        return len(bonds) == 3 and sum(b.refine_edge for b in bonds) == 1

    def _target(self):
        """Return the neighbour triangle to be marked for refinement, or None."""
        if len(self.ts) != 2:
            return None
        t0, t1 = self.ts
        if t0 == t1 or not self._valid_tri(t0) or not self._valid_tri(t1):
            return None
        if not self.g.has_edge(t0, t1):
            return None

        for src, dst in ((t0, t1), (t1, t0)):
            edge = self.g.edges[src, dst]
            src_bond = self.g.nodes[src]["bonds"][edge["from_bond"]]
            dst_bonds = [
                b for b in self.g.nodes[dst]["bonds"] if b.b != edge["to_bond"]
            ]
            if any(b.break_edge for b in self.g.nodes[dst]["bonds"]):
                continue
            if not src_bond.break_edge:
                continue
            if not any(b.refine_edge for b in dst_bonds):
                continue
            return dst

        return None

    def iff(self):
        return self._target() is not None

    def apply(self):
        t = self._target()
        if t is None:
            return False

        for b in self.g.nodes[t]["bonds"]:
            if b.refine_edge:
                b.break_edge = True
                return True

        return False
