from base import Rule


class P0(Rule):
	@property
	def _compat_divisible(self):
		return self.g.compat_divisible(self.ts[0])

	def iff(self):
		return len(self.ts) == 1 and self._compat_divisible and not self.tris[0]["refine"]

	def apply(self):
		self.g.add_node(self.ts[0], refine=True) # r: 0 -> 1
