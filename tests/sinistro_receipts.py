"""Interruptions and stale registration evidence, with synthetic records only."""
import argparse
from pathlib import Path
import tempfile
from unittest.mock import patch

from flip_siril import write
import sinistro_workflow as task


def interrupted(base):
    lab = base/'lab'
    raw = base/'synthetic'
    raw.write_bytes(b'controls')
    positions = base/'positions'
    positions.mkdir()
    rows = [(i, raw.name) for i in range(6)]
    write(positions/'positions.json', dict(edge=0, frames=[dict(id=i) for i, _ in rows], failures=[]))
    write(positions/'metrics.json', dict(positions=task.sha(positions/'positions.json'),
          sources=[task.sha(raw)]*2, split='development', edge=0, failures=[], failed_frames=0))
    options = argparse.Namespace(raw=base, lights=raw, calibrations=raw, cli=raw, siril=raw,
                                 positions=positions, split='development', root=lab, action='audit')
    # Interrupt the driver immediately after a complete conversion.
    def abort(cli, siril, original, pos, root):
        stage = root/'assembly'
        (stage/'detector').mkdir(parents=True)
        products = task.names(stage/'detector', original)
        for dest in task.paths(products):
            dest.write_bytes(b'controls')
        write(stage/'images.json', dict(exact=True, edge=0, cli=task.sha(cli), inputs=[task.sha(raw)]*6,
                                        outputs=list(map(task.sha, task.paths(products)))))
        raise InterruptedError('stopped after conversion')
    with patch.object(task, 'inventory', return_value=(rows, [], [])), \
         patch.object(task, 'audit', side_effect=abort), \
         patch.object(task, 'paired', side_effect=AssertionError('Started before motion audit completed')):
        try:
            task.execute(options)
        except InterruptedError:
            pass
        else:
            raise AssertionError('Expected interruption')
        options.action = 'paired'
        try:
            task.execute(options)
        except FileNotFoundError as e:
            assert Path(e.filename).name == 'complete.json'
        else:
            raise AssertionError('Interrupted motion audit accepted')
    print('Interrupted audit stopped timing')
    return options


def changed(a):
    for case in ('full', 'gap'):
        folder = a.root/case
        (folder/'reports').mkdir(parents=True)
        for engine in ('blood','siril'):
            result = folder/('unaligned-'+engine)
            result.mkdir()
            write(result/'result.json', dict(produced=False))
        write(folder/'reports/motion.json', dict(methods={}, blocked='unverified endpoint'))
    write(a.root/'complete.json', task.audit_state(a.root, 6))
    task.require_audit(a.root, 6)
    (a.root/'gap/reports/motion.json').write_text('{"methods": {}}')
    try:
        task.require_audit(a.root, 6)
    except AssertionError as issue:
        assert 'Changed motion' in str(issue)
    else:
        raise AssertionError('Changed full/gap audit accepted')
    print('Changed gapped endpoint status rejected')


def stale(a):
    folder = a.root/'full'
    dest = folder/'unaligned'
    dest.mkdir()
    group = {'L': [a.lights]}
    write(dest/'lock.json', task.lock(a.cli, a.siril, group, folder, a.positions))
    # A recorded refusal must remain a refusal during quality and recovery.
    plan = {}
    for engine in ('blood', 'siril'):
        trials = []
        for label in ('warm','1','2','3','4','5'):
            trial = dest/label/engine
            trial.mkdir(parents=True)
            row = dict(option=None, produced=False, failure='control')
            write(trial/'result.json', row)
            trials.append(row)
        plan[engine] = task.outcome(trials)
        assert not plan[engine]['completed'] and 'rss' not in plan[engine]
    write(dest/'paired.json', plan)
    task.verify_pairs(a, group, folder)
    (dest/'5/siril/result.json').write_text('{"option":null,"produced":false,"failure":"other"}')
    try:
        task.verify_pairs(a, group, folder)
    except AssertionError:
        print('Changed individual measurement rejected')
    else:
        raise AssertionError('Changed measurement accepted')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as tmp:
        fixture = interrupted(Path(tmp))
        changed(fixture)
        stale(fixture)
