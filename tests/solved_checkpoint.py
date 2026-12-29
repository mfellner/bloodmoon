"""An existing four-tap field checkpoint must remain recoverable with its producer."""
import argparse
from pathlib import Path
import subprocess
import tempfile

import field
import omega


def run(cli, root, *args, status=0):
    p = subprocess.run([cli, *args], cwd=root, capture_output=True, timeout=120)
    assert p.returncode == status, (args[0], p.returncode, p.stderr[:120])
    return p


def check(old, new, sources, root):
    files = [sources/'development'/k/'input.fit' for k in field.DEVELOPMENT[0]]
    before = list(map(omega.sha, files))
    for report in ('field', 'pairs'):
        result = [run(cli, root, 'registration', report, *files).stdout for cli in (old, new)]
        assert result[0] and result[0] == result[1]
    direct = []
    for i, cli in enumerate((old, new)):
        path = root/f'plain-{i}.fit'
        run(cli, root, 'stack', 'mean', path, '--field', *files)
        direct.append(omega.sha(path))
        key = root/f'set-{i}.bmresume'
        first = root/f'resumed-{i}.fit'
        run(cli, root, 'resume', 'mean', key, first, '--field', *files)
        assert direct[-1] == omega.sha(first)
        tiles = sorted(root.glob(key.name+'.tile.*'))
        assert len(tiles) >= 3
        # Simulate one missing tile only in a newly generated checkpoint.
        missing = tiles.pop()
        expected = omega.sha(missing)
        missing.unlink()
        members = [key] + tiles
        stored = list(map(omega.sha, members))
        unsafe = root/'unsafe.fit'
        other = (old, new)[1-i]
        failure = run(other, root, 'resume', 'mean', key, unsafe, '--field', *files, status=1)
        assert b'matching source' in failure.stderr
        assert not unsafe.exists() and not missing.exists()
        assert list(map(omega.sha, members)) == stored
        replay = root/f'complete-{i}.fit'
        run(cli, root, 'resume', 'mean', key, replay, '--field', *files)
        assert omega.sha(replay) == direct[-1] and omega.sha(missing) == expected
        assert list(map(omega.sha, members)) == stored
    assert direct[0] != direct[1]
    assert list(map(omega.sha, files)) == before
    print('Reports identical. Both mixed resumes refused. Both producers recovered', *direct)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for k in ('old', 'new', 'sources'):
        arg.add_argument(k, type=Path)
    a = arg.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        check(a.old.resolve(), a.new.resolve(), a.sources.resolve(), Path(tmp))
