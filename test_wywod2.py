from math import isclose

from test_wywod1 import area, assert_conforming
from wywod2 import run_wywod2


def test_wywod2_sequence():
    g, steps = run_wywod2()
    assert [title for title, _ in steps] == [
        'Stan początkowy',
        'Adaptacja 1: P0(T0)', 'Adaptacja 1: P1(T0)', 'Adaptacja 1: P3(T0, T1)',
        'Adaptacja 2: P0(T9)', 'Adaptacja 2: P1(T9)', 'Adaptacja 2: P2(T9, T7)',
        'Adaptacja 2: P3(T7, T6)', 'Adaptacja 2: P3(T9, T13)',
        'Adaptacja 3: P0(T16)', 'Adaptacja 3: P1(T16)', 'Adaptacja 3: P2(T16, T8)',
        'Adaptacja 3: P4(T8)', 'Adaptacja 3: P3(T16, T20)',
    ]
    assert [len(s) for _, s in steps] == [8, 8, 8, 10, 10, 10, 10, 12, 14, 14, 14, 14, 15, 17]
    assert set(g) == {'T2', 'T3', 'T4', 'T5', 'T10', 'T11', 'T12', 'T14', 'T15',
                      'T17', 'T18', 'T19', 'T21', 'T22', 'T23', 'T24', 'T25'}


def test_wywod2_conformity():
    g, steps = run_wywod2()
    initial = steps[0][1]
    for _, state in steps:
        assert_conforming(state)
        assert isclose(area(state), area(initial))
    for i in (3, 8, 13):
        state = steps[i][1]
        assert all(not data['refine'] and not any(b.break_edge for b in data['bonds'])
                   for _, data in state.nodes(data=True))
    assert not g.compat_stack
    assert all(g.nodes[t]['verts'] == initial.nodes[t]['verts'] for t in ('T2', 'T3', 'T4', 'T5'))


def test_wywod2_generations():
    g, steps = run_wywod2()
    assert all(state.nodes[t]['generation'] == generation
               for index, generation, labels in [
                   (3, 2, ('T8', 'T9', 'T10', 'T11')),
                   (7, 2, ('T12', 'T13', 'T14', 'T15')),
                   (8, 3, ('T16', 'T17', 'T18', 'T19')),
                   (12, 3, ('T20', 'T21')),
                   (13, 4, ('T22', 'T23', 'T24', 'T25'))]
               for state in [steps[index][1]] for t in labels)
