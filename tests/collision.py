"""Exercise exclusive output publication from four real CLI processes."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import threading


def main(cli):
    if not __debug__:
        raise RuntimeError("Enable assertions for this test")
    cli = Path(cli).resolve()
    sample = Path('assets/orion.jpg').resolve()
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)

        def run(*args):
            return subprocess.run([cli, 'process', *args], cwd=root,
                                  capture_output=True, timeout=60)

        assert run(sample, 'source.fit', 'mono').returncode == 0
        source = (root/'source.fit').read_bytes()
        choices = ['rotate=90', 'rotate=180', 'rotate=270', 'mirror']
        for index, op in enumerate(choices):
            assert run('source.fit', f'reference{index}.fit', op).returncode == 0
        expected = [(root/f'reference{i}.fit').read_bytes() for i in range(len(choices))]
        assert len(set(expected)) == len(choices)
        for attempt in range(3):
            barrier = threading.Barrier(len(choices))
            name = f'competing {attempt}.fit'

            def compete(op):
                barrier.wait(timeout=10)
                return run('source.fit', name, op)

            with ThreadPoolExecutor(max_workers=len(choices)) as pool:
                results = list(pool.map(compete, choices))
            won = [i for i, job in enumerate(results) if job.returncode == 0]
            print('Concurrent exports', attempt+1, 'winners', len(won))
            assert len(won) == 1
            assert (root/name).read_bytes() == expected[won[0]]
            for i, job in enumerate(results):
                if i != won[0]:
                    assert job.returncode == 1 and b'Output exists' in job.stderr
            assert not list(root.glob('.*blood-tmp*'))
        # All files in this block are disposable generated fixtures.
        alias = root/'alias.fit'
        os.link(root/'source.fit', alias)
        for path in [alias, root/'link.fit']:
            if path != alias:
                path.symlink_to('source.fit')
            attempt = run('source.fit', path, 'mirror', '--force')
            assert attempt.returncode == 1 and b'input' in attempt.stderr
            assert path.read_bytes() == source
        # An indirectly supplied calibration image is still an input.
        recipe = root/'step.txt'
        recipe.write_text('sub=source.fit\n')
        for op in ['sub=source.fit', '@step.txt']:
            proc = run('reference2.fit', alias, op, '--force')
            assert proc.returncode == 1 and b'input' in proc.stderr
        proc = subprocess.run([cli, 'stack', 'mean', alias, '@step.txt',
                               'reference1.fit', 'reference2.fit', '--force'],
                              cwd=root, capture_output=True, timeout=60)
        assert proc.returncode == 1 and b'input' in proc.stderr
        assert alias.samefile(root/'source.fit')
        assert (root/'link.fit').is_symlink()
        dangling = root/'dangling.fit'
        dangling.symlink_to('missing.fit')
        assert run('source.fit', dangling, 'mirror').returncode == 1
        assert dangling.is_symlink() and not (root/'missing.fit').exists()
        # Explicit replacement still works on an unrelated existing export.
        assert run('source.fit', 'reference1.fit', 'mirror', '--force').returncode == 0
        assert (root/'reference1.fit').read_bytes() == expected[3]
        assert not list(root.glob('.*blood-tmp*'))
        print('Aliases protected, existing independent copy replaced on request')
        assert (root/'source.fit').read_bytes() == source


if __name__ == '__main__':
    main(sys.argv[1])
