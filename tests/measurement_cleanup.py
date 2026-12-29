"""A failed BM-130 measurement must stop its job and leave other jobs alone."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from lco import measure, timed_group


def run(root):
    from dslr_night import timed
    import paired_recovery
    assert paired_recovery.timed is timed
    wait = [sys.executable, '-c', 'import time; time.sleep(8)']
    commands = [
        sys.executable, '-c',
        "import os,time; from pathlib import Path; "
        "Path('started').write_text(str(os.getpid())); time.sleep(8)",
    ]
    with subprocess.Popen(wait, cwd=root, start_new_session=True) as other:
        try:
            with (root/'timeout.log').open('xb') as log:
                try:
                    timed_group(commands, root, log, 1)
                except subprocess.TimeoutExpired:
                    pass
                else:
                    raise AssertionError('Expected timeout')
            child = int((root/'started').read_text())
            for _ in range(50):
                try:
                    os.kill(child, 0)
                except ProcessLookupError:
                    break
                time.sleep(.025)
            else:
                raise AssertionError('An interrupted child was still running')
            assert other.poll() is None
            print('Timed child gone, separate child uninterrupted')
        finally:
            if other.poll() is None:
                other.terminate()
            other.wait(timeout=5)
    for code in (0, 1):
        seconds, rss = measure(sys.executable, root, f'status-{code}',
                               ['-c', f'raise SystemExit({code})'], code)
        assert rss > 0 and seconds > 0
        log = root / f'dslr-{code}.log'
        try:
            row = timed(log, root, [sys.executable, '-c', f'raise SystemExit({code})'])
        except subprocess.CalledProcessError as e:
            assert code == e.returncode == 1
        else:
            assert row['exit'] == code == 0 and row['peak_rss'] > 0
        assert log.with_suffix('.json').is_file()


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp))
