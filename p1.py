from base import Rule


class P1(Rule):

    def iff(self):
        if len(self.ts) != 1:
            return False

        tri = self.ts[0]

        if tri not in self.g:
            return False

        tri_data = self.tris[0]
        bonds = tri_data.get("bonds", [])

        if len(bonds) != 3:
            return False

        if self.g.has_edge(tri, tri):
            return False

        if not tri_data.get("refine", False):
            return False

        if any(bond.break_edge for bond in bonds):
            return False

        if sum(bond.refine_edge for bond in bonds) != 1:
            return False

        return True

    def apply(self):
        if not self.iff():
            return False

        for bond in self.tris[0]["bonds"]:
            if bond.refine_edge:
                bond.break_edge = True
                return True

        return False