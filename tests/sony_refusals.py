"""Verify byte-preserving refusals on the three two-download ARW controls."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile

from sony_detector import damage, digest

SOURCES = {
    'DSC02928.ARW': '7c77645edf9fea1b84d803fbd428c02aaecfd55254a5be3fdf66d3088d77b1d3',
    'DSC03041.ARW': '66f7556ee2922cc728f7bb7ac33843e45b5a2470aa936fece4d7bb422ba41fcf',
    'A7mkII-Fireworks-04-04-15-10.ARW': '7e875c25aa0a0e114a050550fc5a8b265f5ab838ee4fe1670d8fdd0e6f51f17f',
}


def refusal(cli, module, source, folder, kind):
    dest = folder/'result.fit'
    before = digest(source)
    entries = set(folder.iterdir())
    proc = subprocess.run([cli, 'process', source, dest], cwd=folder, capture_output=True, timeout=90)
    assert proc.returncode == 1, (kind, proc.returncode)
    reason = b'Invalid dimensions or crop bounds.' if kind == 'oversize' else b'Unknown file format or codec error.'
    assert (proc.stdout+proc.stderr).strip() == reason, kind
    assert not dest.exists() and set(folder.iterdir()) == entries, kind
    runner = Path(__file__).with_suffix('.mjs').resolve()
    subprocess.run(['node', runner, module, source, kind], cwd=folder, check=True, timeout=90)
    assert set(folder.iterdir()) == entries and digest(source) == before, kind


def audit(cli, module, root):
    print('CLI', digest(cli), 'Wasm', digest(module))
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        tmp = folder/'broken.arw'
        for name, sha in SOURCES.items():
            first, second = [root/f'mc{i}-{name}' for i in (1, 2)]
            assert not first.samefile(second)
            assert digest(first) == digest(second) == sha
            tags = subprocess.check_output([
                'exiftool', '-n', '-s3', '-Model', '-SubIFD:Compression', '-SubIFD:BitsPerSample',
                '-SubIFD:ImageWidth', '-SubIFD:ImageHeight', first
            ], text=True, timeout=30).splitlines()
            compressed = name.startswith('A7mkII')
            assert tags[:2] == (['ILCE-7M2', '32767'] if compressed else ['ILCE-7M3', '1'])
            assert tags[2:] == ['14', '6048', '4024']
            if compressed:
                refusal(cli, module, first, folder, 'compressed')
                print('1 real compressed file refused')
            else:
                data = bytearray(first.read_bytes())
                seen = set()
                for kind, loc, value in damage(data):
                    previous = data[loc:loc+len(value)]
                    assert kind not in seen and previous != value and len(previous) == len(value)
                    data[loc:loc+len(value)] = value
                    tmp.write_bytes(data)
                    data[loc:loc+len(value)] = previous
                    refusal(cli, module, tmp, folder, kind)
                    seen.add(kind)
                assert hashlib.sha256(data).hexdigest() == sha and len(seen) == 18
                tmp.write_bytes(memoryview(data)[:-1])
                refusal(cli, module, tmp, folder, 'truncation')
                tmp.unlink()
                print(len(seen)+1, 'disposable cases refused for', sha)
            assert digest(first) == digest(second) == sha


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for key in ('cli','module','root'):
        arg.add_argument(key, type=Path)
    a = arg.parse_args()
    audit(a.cli.resolve(), a.module.resolve(), a.root.resolve())
