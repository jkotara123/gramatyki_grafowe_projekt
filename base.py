class Rule:
	"""Abstract base class for rules. """

	def __init__(self, g, ts):
		"""Creates an application attempt of a production for triangles ts. """
		self.g = g
		self.ts = ts

	@property
	def tris(self):
		"""Triangle data (refine flag + bonds + verts) for triangles. """
		return [self.g.nodes[t] for t in self.ts]

	def iff(self):
		"""Rule criteria, if satisfied the rule can be applied. """
		return NotImplemented

	def apply(self):
		"""Apply the rule. """
		return NotImplemented
