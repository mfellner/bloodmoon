"""BM-120. Count decoded rows. Only the disposable test build writes counters.

Build once on each revision before comparing. Run the synthetic cases before
the NGC 896 development cases. Never use these binaries to measure speed.
"""
import argparse
import hashlib
import io
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

import numpy as np
from astropy.io import fits

import lco


ROOT = Path(__file__).resolve().parents[1]
DECODE = 'rice_rows(table,bytes[at..at+end-begin],a,index,n,stopped)?'
TRACE = ('let samples=' + DECODE + '\n'
         '        let stats=std.bytes.Bytes.new()\n'
         '        stats.push_str("${a.w} ${a.h} $index $n $first $past\\n")\n'
         '        let log=std.sys.Fs.open("rice.trace",.Append) ?? { fail .Write }\n'
         '        defer { let _=try std.sys.Fs.close(move log) }\n'
         '        std.sys.Fs.write_all(log,stats.view_of()) ?? { fail .Write }\n'
         '        return move samples')


def digest(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src, 'sha256').hexdigest()


def build(probe, revision):
    assert not probe.exists() and not probe.is_symlink()
    assert '0.0.25' in subprocess.check_output(['blood', '--version'], text=True)
    with tempfile.TemporaryDirectory(dir=probe.parent) as tmp:
        folder = Path(tmp)
        if revision:
            archive = subprocess.check_output(
                ['git', 'archive', '--format=tar', revision, 'package.blood', 'package.lock', 'src'],
                cwd=ROOT)
            with tarfile.open(fileobj=io.BytesIO(archive)) as files:
                files.extractall(folder, filter='data')
        else:
            for name in ['package.blood', 'package.lock']:
                shutil.copyfile(ROOT/name, folder/name)
            shutil.copytree(ROOT/'src', folder/'src')
        lock = digest(folder/'package.lock')
        disk = folder/'src/disk.blood'
        print('Original disk module', digest(disk), flush=True)
        code = disk.read_text()
        assert code.count('return '+DECODE) == 1
        disk.write_text(code.replace('return '+DECODE, TRACE))
        subprocess.run(['blood', 'pkg', 'fetch'], cwd=folder, check=True, timeout=180)
        subprocess.run(['blood', 'build', 'bloodmoon.main', '--frozen', '-o', 'count_rows'],
                       cwd=folder, check=True, timeout=360)
        assert lock == digest(folder/'package.lock')
        with (folder/'count_rows').open('rb') as src, probe.open('xb') as dest:
            shutil.copyfileobj(src, dest)
        probe.chmod(0o500)
    print('Row recorder', digest(probe), flush=True)


def count(root, tag, args, cli, shape, expected=0):
    log = root/(tag+'.log')
    trace = root/'rice.trace'
    trace.touch(exist_ok=False)
    with log.open('xb') as stream:
        code = lco.timed_group([cli, *args], root, stream, 2400)
    assert code == expected, (tag, code)
    total = np.zeros(shape[0], dtype='i8')
    report = root/(tag+'.rows')
    assert not report.exists()
    trace.rename(report)
    for line in report.read_text().splitlines():
        w, h, start, n, first, past = map(int, line.split())
        assert (h, w) == shape and 0 <= start < start+n <= w*h
        assert first == start//w and past == (start+n+w-1)//w
        total[first:past] += 1
    print(tag, 'decoded rows', total.sum(), 'per row', (int(total.min()), int(total.max())),
          flush=True)
    return total


def synthetic(root, old, new, real):
    shape = 581, 2400
    rng = np.random.default_rng(411)
    a = rng.integers(-32768, 32768, shape, dtype='i2')
    b = rng.integers(0, 65536, shape, dtype='u2')
    c = rng.integers(-65536, 65536, shape, dtype='i4')
    a[0], b[-1] = -32768, 65535
    files = []
    for i, data in enumerate([a, b, c]):
        file = root/f'rows{i}.fits.fz'
        fits.CompImageHDU(data, compression_type='RICE_1').writeto(file)
        np.testing.assert_array_equal(fits.getdata(file), data)
        files.append(file)
    plain = root/'plain.fit'
    fits.writeto(plain, a)
    before = list(map(digest, files+[plain]))
    reference = np.mean([a, b, c], axis=0, dtype='f8').astype('f4')
    for tag, paths, k in [('all', files, 3), ('mixed', [plain, *files[1:]], 2)]:
        hashes = set()
        for name, cli in [('old', old), ('new', new), ('real', real)]:
            label = tag+'-'+name
            output = root/(label+'.fit')
            counts = count(root, label, ['stack', 'mean', output, *paths], cli, shape)
            hashes.add(digest(output))
            np.testing.assert_array_equal(fits.getdata(output), reference)
            if name == 'old':
                assert counts.min() == k and counts.max() > k
            else:
                assert np.all(counts == (k if name == 'new' else 0))
        assert len(hashes) == 1
        for name, cli in [('initial', old), ('reopen', new), ('fresh', new)]:
            label = tag+'-'+name
            output = root/(label+'.fit')
            save = tag+('-other' if name == 'fresh' else '')+'.bmresume'
            counts = count(root, label, ['resume', 'mean', save, output, *paths], cli, shape)
            assert digest(output) in hashes
            if name == 'initial':
                assert counts.min() == k
                original = counts
            elif name == 'reopen':
                assert not counts.any()
            else:
                np.testing.assert_array_equal(counts, original)
    damaged = root/'bad.fz'
    damaged.write_bytes(files[0].read_bytes()[:-2880])
    count(root, 'truncated', ['stack', 'mean', 'bad.fit', damaged, *files[1:]], new, shape, 1)
    assert not (root/'bad.fit').exists()
    assert before == list(map(digest, files+[plain]))


def field(root, old, new, real, development):
    import mono_night as mono
    src = development/'raw'
    sources, _ = mono.verify_sources(src, 'development', development/'development.json')
    paths = mono.common.paths(sources)
    roles = mono.roles(sources)
    assert roles == 'L'*3+'B'*34+'D'*10+'F'*5
    before = list(map(digest, paths))
    for stage, options in [('direct', []), ('registered', ['--similarity'])]:
        checks, rows = set(), {}
        for tag, cli in [('old', old), ('new', new), ('real', real)]:
            label = stage+'-'+tag
            output = root/(label+'.fit')
            recipe = mono.sutherland.command(paths, roles, output, *options)
            rows[tag] = count(root, label, recipe, cli, mono.SIZE)
            checks.add(digest(output))
            print(label, mono.identity(output), flush=True)
            assert before == list(map(digest, paths))
        assert len(checks) == 1 and not rows['real'].any()
        assert rows['old'].sum() > rows['new'].sum() > 0
        if stage == 'direct':
            # 34 biases and 5 flats for normalization, then all sources.
            assert np.all(rows['new'] == 34+5+len(paths))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    cmd = arg.add_subparsers(dest='command', required=True)
    compile_cmd = cmd.add_parser('build')
    compile_cmd.add_argument('probe', type=Path)
    compile_cmd.add_argument('--revision', choices=['db4df7e3cb34a4ca4a071bfecba2161586e57321'])
    check_cmd = cmd.add_parser('check')
    for key in ('old', 'new', 'real', 'output'):
        check_cmd.add_argument(key, type=Path)
    check_cmd.add_argument('--development', type=Path)
    args = arg.parse_args()
    if args.command == 'build':
        build(args.probe.absolute(), args.revision)
    else:
        folder = args.output.resolve()
        folder.mkdir()
        programs = [p.resolve(strict=True) for p in [args.old, args.new, args.real]]
        print('Binaries', list(map(digest, programs)), flush=True)
        if args.development:
            field(folder, *programs, args.development.resolve(strict=True))
        else:
            synthetic(folder, *programs)
