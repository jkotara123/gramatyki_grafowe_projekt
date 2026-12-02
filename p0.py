from base import Rule


class P0(Rule):
	@property
	def _compat_divisible(self):
		t, = self.ts
		return self.g.compat_divisible(t)

	def iff(self):
		if len(self.ts) != 1:
			return False
		tri, = self.tris
		return self._compat_divisible and not tri["refine"]

	def apply(self):
		t, = self.ts
		self.g.add_node(t, refine=True) # r: 0 -> 1
