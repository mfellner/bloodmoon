"""Audit the complete cross-midnight Sutherland roster in mixed detector sizes.

Preserve the original central-window comparison and include all 75 previously
oversized controls. See tracking/independent-nights.md. No network or new fit.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

from sutherland import check_roster, inventory, selection, sha256


MASTER = '884b1029dda12160856fb3c3b92ab7f3800877fb5894a49a9c273560fb7a3326'


def verify(items):
    assert len(items) == len({row[0] for row in items}) == 210
    assert len({row[1] for row in items}) == 210
    assert all(len(row) == 4 and type(row[3]) is bool for row in items)
    assert all(row[3] == (i < 95) for i, row in enumerate(items))
    assert Counter(row[2] for row in items if row[3]) == dict(L=46, B=34, D=10, F=5)


def controls():
    from copy import deepcopy
    rows = [[str(i), str(i+1000), c, i<95]
            for i,c in enumerate('L'*46+'B'*34+'D'*10+'F'*5+'L'*115)]
    verify(rows)
    for op in ('missing','same digest','same name','replaced','wrong role','moved','wrong type'):
        changed = deepcopy(rows)
        if op == 'missing':
            changed.pop()
        elif op == 'same digest':
            changed[0][1] = changed[1][1]
        elif op == 'same name':
            changed[0][0] = changed[1][0]
        elif op == 'replaced':
            changed[170][3] = True
        elif op == 'wrong role':
            changed[32][2] = 'F'
        elif op == 'moved':
            changed[21],changed[97] = changed[97],changed[21]
        elif op == 'wrong type':
            changed[0][3] = 1
        try:
            verify(changed)
        except AssertionError:
            continue
        raise AssertionError('Accepted '+op)


def prepare(raw, audit, output):
    rows = list(inventory(raw, 'combined'))
    check_roster(rows, 'combined')
    keep, roles = selection(rows)
    yes = [[p.name, sha256(p), code, True] for p, code in zip(keep, roles, strict=True)]
    no = [[p.name, sha256(p), code, False] for p, code, selected, _, _ in rows if not selected]
    combined = yes+no
    verify(combined)
    # Check that projecting back to the original experiment is lossless.
    central = {p.name for p, _, _, small, _ in rows if small}
    prior = json.loads((audit/'review.json').read_bytes())
    assert len(central) == 135 and prior['rows'] == [r for r in combined if r[0] in central]
    assert prior['sha256'] == sha256(audit/'master.fit') == MASTER
    with output.open('x') as out:
        json.dump(dict(rows=combined, sha256=MASTER, detectors=len(combined)), out)
    print('All 210 inputs verified, 95 selected, 115 controls. Master', MASTER)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for key in ('raw', 'audit', 'output'):
        arg.add_argument(key, type=Path)
    a = arg.parse_args()
    controls()
    prepare(a.raw, a.audit, a.output)
