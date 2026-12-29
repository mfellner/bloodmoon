"""Audit stable IDs and progress against the frozen 950860e roadmap."""
import hashlib
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1] / 'tracking'
OPEN = {12, 18, 21, 22, 31, 37, 52, 62, 81, 87, 90, 100, 102, 109, 120, 121, 126,
        128, 129, 130, 131}
FINAL = {128, 129, 130, 131}
CHECKBOXES = '0ddb1804133fc4e79d5023d9a9766e5622dbc9f93ba6b4536045560356f5735a'


def audit(roadmap, register):
    items = re.findall(r'^- \[([ x])\] (.+)$', roadmap, re.M)
    if len(items) != 131:
        raise ValueError('Expected exactly 131 roadmap checks')
    frozen = ''.join(f'- [{" " if k in OPEN else "x"}] {label}\n'
                     for k, (_, label) in enumerate(items, 1))
    if hashlib.sha256(frozen.encode()).hexdigest() != CHECKBOXES:
        raise ValueError('Roadmap identity, order or scope differs from 950860e')
    rows = re.findall(r'^\| BM-(\d{3}) \| (Open|Done) \| (.+?) \| (.+?) \|$', register, re.M)
    pending = {k for k, (mark, _) in enumerate(items, 1) if mark == ' '}
    ids = {int(row[0]) for row in rows}
    if not OPEN | pending <= ids or len(ids) != len(rows):
        raise ValueError('Missing or duplicated acceptance ID')
    for digits, state, requirement, evidence in rows:
        k = int(digits)
        if not 1 <= k <= len(items) or requirement != items[k-1][1]:
            raise ValueError(f'BM-{digits} has changed meaning')
        if (state == 'Open') != (k in pending):
            raise ValueError(f'BM-{digits} status differs from roadmap')
        if state == 'Done' and not (re.search(r'\[[^]]+\]\([^)]+\)', evidence)
                                    and re.search(r'\b[0-9a-f]{7,40}\b', evidence)):
            raise ValueError(f'BM-{digits} needs linked evidence and tested revision')
    summary = (f'{131-len(pending)}/131 complete · {len(pending)} open · '
               f'{len(FINAL-pending)}/4 final validation gates complete.')
    if f'**{summary}**' not in register:
        raise ValueError('Update register totals')
    return summary


if __name__ == '__main__':
    print(audit((ROOT/'roadmap.md').read_text(), (ROOT/'v1-acceptance.md').read_text()))
