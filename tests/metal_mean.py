"""Reproduce the BM-121 Blood CPU/Metal comparison on Apple silicon.

Build in an isolated copy. The shipping package and its FFI permissions
are never modified. Use the public archive in tracking/acceleration.md.
"""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile


TESTS = Path(__file__).resolve().parent
PROJECT = TESTS.parent


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def build(probe):
    assert not probe.exists() and not probe.is_symlink()
    assert platform.system() == 'Darwin' and platform.machine() == 'arm64'
    assert '0.0.27' in subprocess.check_output(['blood', '--version'], text=True)
    package = (PROJECT/'package.blood').read_text()
    lock = PROJECT/'package.lock'
    source = TESTS/'metal_mean.blood.in'
    code = source.read_text()
    extra = set(re.findall(r'@objc(?:_class)?\("([^"]+)"\)', code))
    extra |= set(re.findall(r' = "((?:MTL|MPS)\w+)"', code))
    symbols = ''.join('            "' + k + '",\n' for k in sorted(extra) if f'"{k}"' not in package)
    assert package.count('symbols: [') == package.count('frameworks: ["AppKit"]') == 1
    package = package.replace('symbols: [\n', 'symbols: [\n' + symbols)
    package = package.replace('frameworks: ["AppKit"]',
                              'frameworks: ["AppKit", "Metal", "MetalPerformanceShaders"]')
    with tempfile.TemporaryDirectory(dir=probe.parent) as tmp:
        folder = Path(tmp)
        shutil.copytree(PROJECT/'src', folder/'src')
        shutil.copyfile(lock, folder/lock.name)
        # Replace just the executable entry point in the temporary package.
        entry = folder/'src'/'main.blood'
        preamble, mark, body = entry.read_text().partition('pub fn main() -> u8 {')
        assert mark and '\nfn ' not in body and '\npub fn ' not in body and '\npriv fn ' not in body
        entry.write_text(preamble)
        (folder/'package.blood').write_text(package)
        with (folder/'src'/source.stem).open('x') as out:
            out.write(code)
        subprocess.run(['blood','pkg','fetch'], cwd=folder, check=True, timeout=180)
        subprocess.run(['blood','build','bloodmoon.main','--frozen','-o','profile_mean'],
                       cwd=folder, check=True, timeout=300)
        assert digest(lock) == digest(folder/lock.name)
        with (folder/'profile_mean').open('rb') as src, probe.open('xb') as dest:
            shutil.copyfileobj(src, dest)
        probe.chmod(0o500)
    print('Blood driver', digest(source), 'probe', digest(probe), flush=True)


def export(path, data):
    from astropy.io import fits
    fits.writeto(path, data.astype('f4'))
    path.chmod(0o400)
    return path


def invoke(probe, mode, sources, folder):
    import time
    from lco import timed_group

    folder.mkdir()
    cmd = [probe, mode]
    for src in sources:
        cmd.extend((src, folder/src.name))
    path = folder/'profile.log'
    with path.open('xb') as log:
        begin = time.monotonic_ns()
        code = timed_group(cmd, folder, log, 120)
        elapsed = time.monotonic_ns()-begin
    assert code == 0, (folder.name, code)
    log = path.read_text(errors='replace')
    rows = [list(map(int, row.split(','))) for row in log.splitlines()
            if re.fullmatch(r'\d+,\d+,\d+,\d+', row)]
    assert len(rows) == len(sources) and all(t > 0 and 0 <= gpu <= t for _, _, t, gpu in rows)
    rss = int(re.search(r'(\d+)\s+maximum resident set size', log)[1])
    total = int(re.search(r'^total,(\d+)$', log, flags=re.MULTILINE)[1])
    summed, kernel = (sum(r[k] for r in rows) for k in (2, 3))
    assert rss > 0 and 0 < summed <= total <= elapsed
    return dict(total_ns=total, launcher_ns=elapsed, tile_ns=summed, device_ns=kernel,
                peak_rss=rss, outputs=sum((folder/p.name).stat().st_size for p in sources), tiles=rows)


def check(src, result, stats, device):
    import numpy as np
    from astropy.io import fits
    data = fits.getdata(src)
    # Explicit binary64 accumulation in input order matches the CPU contract.
    wanted = np.zeros(data.shape[1], dtype='f8')
    for row in data:
        wanted += row
    wanted = (wanted/len(data)).astype('f4')
    actual = fits.getdata(result)
    w, h, _, ns = stats
    assert (h, w) == data.shape and actual.shape == (1, w)
    assert actual.dtype.kind == 'f' and actual.dtype.itemsize == 4 and np.isfinite(actual).all()
    assert (ns > 0) == device, (src.name, ns, device)
    delta = np.abs(actual[0].astype('f8')-wanted)
    return dict(n=w, negative=int((actual < 0).sum()), different=int(np.count_nonzero(delta)),
                outside=int((delta > 1e-5*np.maximum(1., abs(wanted))).sum()),
                max_abs=float(delta.max()), sha256=digest(result))


def planted(probe, root):
    import numpy as np
    root.mkdir()
    rng = np.random.default_rng(4332)
    original = np.array([2**27, 1, -2**27, 0, 1, 1, -1, 3], dtype='f4')
    unsafe = np.stack([rng.permutation(original) for _ in range(512)], axis=1)
    signed = rng.integers(-65535, 65536, (8,512)).astype('f4')
    limit = np.full((8, 16), 2**21, dtype='f4')
    limit[:, ::2] *= -1
    over = limit.copy()
    over[0, 0] -= 1
    fractional = signed.copy()
    fractional[-1, -1] += .125
    fixtures = {
        'cancellation': (unsafe, False), 'signed': (signed, True),
        'minimum': (np.array([[65535, 0, 1, -65535], [0, 0, -2, -65535]]), True),
        'boundary': (limit, True), 'beyond': (over, False),
        'fraction': (fractional, False), 'partial': (signed[:, :-1], False),
        'odd': (signed[:7], False),
        'full': (rng.integers(-131072,131073,(128,8192)), True),
        'oversized': (np.zeros((128,8196)), False),
    }
    sources = [export(root/(name+'.fit'), x) for name, (x, _) in fixtures.items()]
    before = list(map(digest, sources))
    result = {}
    for mode in ('diagnostic', 'native', 'guarded', 'disabled'):
        tests = sources[:1] if mode == 'diagnostic' else sources
        stats = invoke(probe, mode, tests, root/mode)
        cases = {}
        for src, tile in zip(tests, stats['tiles'], strict=True):
            metal = mode == 'diagnostic' or (mode == 'guarded' and fixtures[src.stem][1])
            row = check(src, root/mode/src.name, tile, metal)
            cases[src.stem] = dict(device=metal, **row)
            print(mode, src.stem, metal, row['n'], row['different'], row['outside'], row['max_abs'],
                  flush=True)
            if mode != 'diagnostic':
                assert row['different'] == row['outside'] == 0
        result[mode] = dict(cases=cases, **stats)

    bad = [export(root/'rgb.fit', np.zeros((3,4,8))),
           export(root/'nan.fit', np.full((4,8), np.nan))]
    target = root/'invalid.fit'
    for s, d in [(s, target) for s in bad]+[(sources[1], sources[0])]:
        test = subprocess.run([probe,'guarded',s,d], capture_output=True, timeout=30)
        assert test.returncode == 1 and not target.exists()
    assert before == list(map(digest, sources))
    print('Rejected RGB, invalid pixels and overwrite', flush=True)
    return result


def detector(archive, receipt, root):
    import io
    import zipfile
    import numpy as np
    from astropy.io import fits
    from flip_archive import members
    from reserved import NIGHTS

    assert digest(receipt) == NIGHTS['hat4000'][0]
    table = json.loads(receipt.read_bytes())
    lights = [r for r in table if r[2] == 'Light Frame'][:8]
    assert len(lights) == 8
    values = []
    with zipfile.ZipFile(archive) as source:
        assert {e.filename for e in members(source)} == {r[0] for r in table}
        for name, checksum, *_ in lights:
            content = source.read(name)
            assert hashlib.sha256(content).hexdigest() == checksum
            a = fits.getdata(io.BytesIO(content))
            assert a.shape == (890, 1024) and np.isfinite(a).all()
            assert np.array_equal(a, a.astype('f4'))
            values.append(a.astype('f4').ravel())
    files = []
    for i in range(0, len(values[0]), 65536):
        tile = np.stack([r[i:i+65536] for r in values])
        files.append(export(root/f'plane-{i:06}.fit', tile))
    return files, [r[1] for r in lights]


def field(probe, root, archive, receipt):
    import numpy as np
    initial = digest(archive)
    sources, hashes = detector(archive, receipt, root)
    before = list(map(digest, sources))
    runs = {'native': [], 'guarded': []}
    first = None
    for i in range(6):
        order = ('guarded', 'native') if i % 2 == 0 else ('native', 'guarded')
        for mode in order:
            folder = root/f'{i}-{mode}'
            stats = invoke(probe, mode, sources, folder)
            checks = [check(src, folder/src.name, tile, mode == 'guarded')
                      for src, tile in zip(sources, stats['tiles'], strict=True)]
            stats['pixels'] = sum(r['n'] for r in checks)
            stats['max_abs'] = max(r['max_abs'] for r in checks)
            stats['output_sha256'] = [r['sha256'] for r in checks]
            with (folder/'trial.json').open('x') as out:
                json.dump(stats, out, indent=2, allow_nan=False)
            print(i, mode, stats['total_ns'], stats['tile_ns'], stats['device_ns'],
                  stats['peak_rss'], stats['max_abs'], flush=True)
            assert stats['pixels'] == 890*1024 and stats['max_abs'] == 0
            if first is None:
                first = stats['output_sha256']
            assert first == stats['output_sha256']
            assert before == list(map(digest, sources))
            runs[mode].append(stats)
    assert digest(archive) == initial
    summary = {}
    for mode, rows in runs.items():
        summary[mode] = {}
        for key in ('total_ns','tile_ns','device_ns','launcher_ns','peak_rss','outputs'):
            values = [r[key] for r in rows[1:]]
            summary[mode][key] = [min(values), int(np.median(values)), max(values)]
    print(json.dumps(summary, indent=2))
    return dict(archive=initial, receipt=digest(receipt), exposures=hashes, inputs=before,
                runs=runs, summary=summary)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('stage', choices=['build', 'controls', 'profile'])
    arg.add_argument('probe', type=lambda name: Path(name).absolute())
    arg.add_argument('destination', nargs='?', type=Path)
    arg.add_argument('--archive', type=Path, help='Holomon Atik 4000 ZIP')
    arg.add_argument('--receipt', type=Path, help='UTC inventory from flip_archive.py')
    opt = arg.parse_args()
    if opt.stage == 'build':
        build(opt.probe)
        return
    if not opt.destination:
        arg.error('A fresh evidence folder is required')
    root = opt.destination.resolve()
    root.mkdir()
    record = dict(probe=digest(opt.probe), driver=digest(TESTS/'metal_mean.blood.in'),
                  verification=digest(Path(__file__)))
    if opt.stage == 'controls':
        record['controls'] = planted(opt.probe, root/'planted')
    else:
        if not (opt.archive and opt.receipt):
            arg.error('Supply both --archive and --receipt')
        record['profile'] = field(opt.probe, root, opt.archive, opt.receipt)
    assert record['probe'] == digest(opt.probe)
    with (root/'report.json').open('x') as out:
        json.dump(record, out, indent=2, allow_nan=False)
        out.write('\n')


if __name__ == '__main__':
    main()
