"""Replay a browser-exported camera session through the native Mac host."""
import json
import shutil
from pathlib import Path
import subprocess
import sys
from camera_inputs import digest
from lco import measure
from sutherland_ui import build


def checkpoint(cli, paths, trial, expected):
    def run(*args, ok=True, files=paths):
        result = subprocess.run([cli, 'session', *args, *files], cwd=trial,
                                timeout=120, capture_output=True, text=True)
        assert result.returncode == (0 if ok else 1), result.stdout+result.stderr
        return result.stdout+result.stderr

    cp = '--checkpoint=camera.bmresume'
    assert '24,0,0,0' in run('verify', 'saved.bmoon')
    run('duration', 'saved.bmoon', 'same.bmoon', '300')
    assert json.loads((trial/'same.bmoon').read_text()) == json.loads((trial/'saved.bmoon').read_text())
    run('stack', 'same.bmoon', 'initial.fit', cp)
    assert digest(trial/'initial.fit') == expected
    run('stack', 'saved.bmoon', 'initial.fit', cp, ok=False)
    assert digest(trial/'initial.fit') == expected
    shifted = json.loads((trial/'saved.bmoon').read_text())
    shifted[5][1] = '23,0,1,0'
    (trial/'shifted.bmoon').write_text(json.dumps(shifted))
    refusal = run('stack', 'shifted.bmoon', 'wrong.fit', cp, ok=False)
    assert 'detector windows' in refusal and 'version 3 or 4' in refusal
    assert not (trial/'wrong.fit').exists()
    # Corrupt only a private copy of the excluded small frame. Preserve
    # length, leaf name and mtime so only content checks can catch it.
    assert paths[0].name == 'bias-5.fits'
    copy = trial/paths[0].name
    data = bytearray(paths[0].read_bytes())
    data[2880] ^= 1
    copy.write_bytes(data)
    shutil.copystat(paths[0], copy)
    assert copy.stat().st_mtime_ns == paths[0].stat().st_mtime_ns
    run('stack', 'saved.bmoon', 'wrong.fit', cp, ok=False, files=[copy, *paths[1:]])
    assert not (trial/'wrong.fit').exists()
    run('stack', 'saved.bmoon', 'resume.fit', cp)
    assert digest(trial/'resume.fit') == expected
    print('Checkpoint replay, shifted crop, excluded substitution and collision controls passed')


def verify_host(trial, session, expected, registered):
    assert (trial/'view.png').stat().st_size
    saved = json.loads((trial/'saved.bmoon').read_text())
    original = json.loads(session.read_text())
    assert len(saved) == len(original) == (5 if registered else 6)
    for i in (0, *range(2, len(original))):
        assert saved[i] == original[i], i
    lines = (trial/'run.log').read_text().splitlines()
    cancelled = [line.rsplit(',', 1) for line in lines if line.startswith('Cancel ')]
    phases = ['Measuring flats', 'Combining pixels']
    if registered:
        phases[1:1] = ['Building masters', 'Registering light']
    assert [s for s, _ in cancelled] == ['Cancel '+phase for phase in phases]
    for label, ns in cancelled:
        print(trial.name, label, round(int(ns)/1e6, 2), 'ms')
        assert 0 < int(ns) <= 500_000_000
    assert digest(trial/'result.fit') == expected
    return {label: int(ns) for label, ns in cancelled}


def main(cli, session, raw, case, work):
    work.mkdir()
    receipt = json.loads((case/'check.json').read_text())
    rows = receipt['rows']
    paths = [raw/name for name, *_ in reversed(rows)]
    roles = ''.join(role if selected else role.lower() for _, _, role, selected in rows)
    registered = receipt.get('registered', False)
    grouping = receipt.get('grouping', 'night')
    assert grouping in ('date', 'night')
    assert digest(case/('master.fit' if registered else 'reference.fit')) == receipt['sha256']
    assert [digest(p) for p in paths] == [r[1] for r in reversed(rows)]
    build(work/'code', template='camera_ui.blood.in')
    for size in ('compact', 'default'):
        trial = work/size
        trial.mkdir()
        args = [work/'code/trial', roles, *map(str, receipt['shape']), session, *paths,
                '--headless-render', 'view.png', '--frames', '8192', '--'+size]
        if registered:
            args.append('--registered')
        if grouping == 'date':
            args.append('--date')
        seconds, peak = measure(args[0], trial, 'run', args[1:])
        assert peak > 0 and seconds > 0
        latency = verify_host(trial, session, receipt['sha256'], registered)
        stats = dict(seconds=seconds, peak_rss=peak, cancel_ns=latency,
                     frames=len(paths), shape=receipt['shape'], sha256=receipt['sha256'])
        with (trial/'run.json').open('x') as out:
            json.dump(stats, out, indent=2)
            out.write('\n')
    assert (work/'compact/saved.bmoon').read_bytes() == (work/'default/saved.bmoon').read_bytes()
    subprocess.run([cli, 'session', 'stack', 'saved.bmoon', 'replay.fit', *paths],
                   cwd=trial, timeout=1500, check=True)
    assert digest(trial/'replay.fit') == receipt['sha256']
    if not registered and not receipt['field']:
        checkpoint(cli, paths, trial, receipt['sha256'])
    assert [digest(p) for p in paths] == [r[1] for r in reversed(rows)]
    print('Mac restore, pause, cancel, export, reopen and CLI replay', receipt['sha256'])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main(*(Path(p).resolve() for p in sys.argv[1:]))
