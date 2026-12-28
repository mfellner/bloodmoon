"""Regression for FITS replacements which preserve length and mtime."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile


def main(cli):
    if not __debug__:
        raise RuntimeError("Enable assertions for this test")
    cli = Path(cli).resolve()
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)

        def run(*args, expected=0):
            result = subprocess.run([cli, *args], cwd=work, capture_output=True, timeout=60)
            assert result.returncode == expected, (args[:3], result.returncode, result.stderr)
            return result

        for name in ['a.fit', 'b.fit']:
            run('process', Path('assets/orion.jpg').resolve(), name, 'mono')
        inputs = ['a.fit', 'b.fit']
        run('resume', 'mean', 'night.bmresume', 'first.fit', *inputs)
        run('resume', 'mean', 'night.bmresume', 'same.fit', *inputs)
        assert (root / 'first.fit').read_bytes() == (root / 'same.fit').read_bytes()
        original = root / inputs[1]
        stat = original.stat()
        data = bytearray(original.read_bytes())
        initial = bytes(data)
        # Change only a mantissa byte of a float late in the image.
        at = 2880 + 4 * (1280 * 1280 - 20) + 2
        data[at] ^= 16
        original.write_bytes(data)
        os.utime(original, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        assert original.stat().st_mtime_ns == stat.st_mtime_ns
        assert original.stat().st_size == stat.st_size
        run('stack', 'mean', 'changed.fit', *inputs)
        assert (root / 'changed.fit').read_bytes() != (root / 'first.fit').read_bytes()
        result = run('resume', 'mean', 'night.bmresume', 'unsafe.fit', *inputs, expected=1)
        assert b'matching source' in result.stderr and b'new .bmresume' in result.stderr
        assert not (root / 'unsafe.fit').exists()
        assert original.read_bytes() == data
        original.write_bytes(initial)
        os.utime(original, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        run('resume', 'mean', 'night.bmresume', 'retry.fit', *inputs)
        assert (root / 'first.fit').read_bytes() == (root / 'retry.fit').read_bytes()
        print('Verified same-size, same-time replacement, refusal and safe retry')


if __name__ == '__main__':
    main(sys.argv[1])
