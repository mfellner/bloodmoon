"""Exercise native pause, cancel, session recovery and export on the planted four-light test."""
import argparse
import json
from pathlib import Path
import tempfile

from star_ui import run_trial
from sutherland_ui import build, sha256


def run(case,out):
    receipt = json.loads((case/'replay.json').read_bytes())
    files = sorted(case.glob('light-*.fit'))
    assert len(files)==4 and list(map(sha256,files))==receipt['inputs']
    out.mkdir()
    with tempfile.TemporaryDirectory() as work:
        app = Path(work)/'app'
        build(app,template='star_ui.blood.in')
        for layout in ('compact','default'):
            run_trial(app/'trial',out/layout,files,'similarity','run',layout=='compact',
                      receipt['versions'][1]['direct'])
            assert list(map(sha256,files))==receipt['inputs']


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('case',type=Path)
    arg.add_argument('out',type=Path)
    a = arg.parse_args()
    run(a.case.resolve(),a.out.resolve())
