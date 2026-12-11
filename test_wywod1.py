from collections import defaultdict
from math import isclose

from common import TriMesh
from wywod1 import make_group1_mesh, run_wywod1


def area(g):
    return sum(abs((b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0]))/2
               for a, b, c in (data['verts'] for _, data in g.nodes(data=True)))


def assert_conforming(g):
    incidence = defaultdict(list)
    vertices = {v for _, data in g.nodes(data=True) for v in data['verts']}
    for t in g:
        g.assert_tri(t)
        for b in g.nodes[t]['bonds']:
            a, c = g.vert_pos(t, b.b)
            assert a != c
            incidence[frozenset((a, c))].append((t, b.b))
            for v in vertices - {a, c}:
                cross = (c[0]-a[0])*(v[1]-a[1]) - (c[1]-a[1])*(v[0]-a[0])
                dot = (v[0]-a[0])*(v[0]-c[0]) + (v[1]-a[1])*(v[1]-c[1])
                assert not (isclose(cross, 0, abs_tol=1e-9) and dot < -1e-9)
    for sides in incidence.values():
        assert len(sides) in (1, 2)
        for t, b in sides:
            other = next((s for s in sides if s != (t, b)), (None, None))
            assert g.neigh(t, b) == other
            assert g.nodes[t]['bonds'][b].boundary == (len(sides) == 1)


def test_group1_derivation():
    g, steps = run_wywod1()
    assert [name for name, _ in steps] == [
        'Stan początkowy', 'P0(T5)', 'P1(T5)', 'P2(T5, T3)',
        'P3(T3, T2)', 'P3(T5, T3)']
    assert [len(state) for _, state in steps] == [6, 6, 6, 6, 8, 10]
    for _, state in steps:
        assert_conforming(state)
        assert isclose(area(state), area(steps[0][1]))
    assert not g.compat_stack
    assert all(not data['refine'] and not any(b.break_edge for b in data['bonds'])
               for _, data in g.nodes(data=True))
    assert all(g.nodes[t]['verts'] == steps[0][1].nodes[t]['verts'] for t in ('T4', 'T6', 'T7'))
    assert (0, -0.8) in {v for _, d in g.nodes(data=True) for v in d['verts']}
    assert (1, 0) in {v for _, d in g.nodes(data=True) for v in d['verts']}


def test_boundary_refinement():
    g = TriMesh()
    g.add_tri('T', [(0, 0), (2, 0), (0, 1)])
    rules = []
    assert g.refine('T', lambda rule, labels, graph: rules.append(rule))
    assert rules == ['P0', 'P1', 'P4']
    assert len(g) == 2
    assert_conforming(g)


def test_other_initial_triangle():
    g = make_group1_mesh()
    rules = []
    assert g.refine('T2', lambda rule, labels, graph: rules.append(rule))
    assert rules == ['P0', 'P1', 'P3']
    assert len(g) == 8
    assert_conforming(g)
