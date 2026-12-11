from base import Rule


class P0(Rule):
    def iff(self):
        if len(self.ts) != 1 or self.ts[0] not in self.g:
            return False
        tri, = self.tris
        bonds = tri['bonds']
        return (not tri['refine'] and len(bonds) == 3
                and sum(b.refine_edge for b in bonds) == 1)

    def apply(self):
        if not self.iff():
            return False
        self.tris[0]['refine'] = True
        return True
