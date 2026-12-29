"""Crash and recovery checks outside the matched end-to-end trials.

Work only in new private scratch, kill direct child processes only and
change a byte only in a disposable copy. Retain the warm reference intact.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import signal
import struct
import subprocess
import tempfile
import time
import zlib

import dslr_night as dslr
from dslr import sha
from flip_siril import write
from lco import measure, timed_group


def timed(log, cwd, command):
    start = time.monotonic()
    with log.open('xb') as stream:
        code = timed_group(command, cwd, stream, 3600)
    elapsed = time.monotonic()-start
    rss = re.findall(r'(\d+)\s+maximum resident set size', log.read_text(errors='replace'))
    row = dict(seconds=elapsed, peak_rss=int(rss[-1]) if rss else None, exit=code)
    write(log.with_suffix('.json'), row)
    print(log.name, row, flush=True)
    if code:
        raise subprocess.CalledProcessError(code, command)
    assert row['peak_rss']
    return row


def interrupt(command, cwd, evidence, ready, final, seconds=2400):
    start = time.monotonic()
    with (evidence/'interrupt.log').open('xb') as log:
        with subprocess.Popen(command, cwd=cwd, stdout=log, stderr=subprocess.STDOUT) as p:
            try:
                while p.poll() is None and not ready():
                    if time.monotonic()-start >= seconds:
                        raise TimeoutError('No intermediate output')
                    time.sleep(.005)
                assert p.poll() is None, 'Child exited without eligible intermediate output'
                assert not final.exists(), 'Stop point missed before termination'
                p.kill()
                assert p.wait(timeout=15) == -signal.SIGKILL
            finally:
                if p.poll() is None:
                    p.kill()
    assert not final.exists()
    elapsed = time.monotonic()-start
    print('Interrupted', round(elapsed, 3), 'seconds, no final image', flush=True)
    return elapsed


def bad_fits(root, source, cmd, final):
    # A partial header must fail without publishing a destination.
    with source.open('rb') as src, (root/'cut.fit').open('xb') as dest:
        dest.write(src.read(128))
    with (root/'bad.log').open('xb') as log:
        p = subprocess.run(cmd, cwd=root, stdout=log, stderr=subprocess.STDOUT, timeout=90)
    print('Short FITS exit', p.returncode, 'published', final.exists(), flush=True)
    assert p.returncode > 0 and not final.exists()


def changed(path, check):
    stamp = path.stat()
    pos = stamp.st_size//2
    with path.open('r+b') as f:
        f.seek(pos)
        byte = f.read(1)
        assert len(byte) == 1

        def replace(data):
            f.seek(pos)
            assert f.write(data) == 1
            f.flush()
            os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))

        try:
            replace(bytes([byte[0] ^ 1]))
            assert path.stat().st_mtime_ns == stamp.st_mtime_ns
            check()
        finally:
            replace(byte)


def validate_tile(path):
    data = path.read_bytes()
    offset, count = struct.unpack_from('<QQ', data)
    assert offset == int(path.suffix[1:]) and 0 < count <= 131072
    assert len(data) == 24+4*count
    assert zlib.crc32(data[:-4]) == int.from_bytes(data[-4:], 'little')


def blood(cli, files, roles, warm, root, masters=(), align='--similarity'):
    assert len(files) == len(roles) and roles.count('L') >= 2
    root.mkdir()
    original = [sha(p) for p in files]
    good = sha(warm)
    check = 'night.bmresume'
    short = files.copy()
    i = roles.index('L')
    short[i] = 'cut.fit'
    base = ['calibrate', roles, 'mean', 'resumed.fit', *masters]
    dest = root/'resumed.fit'
    flags = [] if align is None else [align]
    bad_fits(root, files[i], [cli, *base, *flags, *short], dest)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        tmp = Path(tmp)
        # Supply only one writable input, a new copy that cannot alias the sky files.
        group = files.copy()
        copy = tmp/files[i].name
        shutil.copyfile(files[i], copy)
        group[i] = copy
        cmd = [*base, '--checkpoint='+check, *flags, *group]
        second = tmp/f'{check}.tile.{min(131072, 2097152//len(files))}'
        elapsed = interrupt([cli, *cmd], tmp, root, second.is_file, tmp/'resumed.fit')
        tiles = {p: sha(p) for p in tmp.glob(check+'.tile.*') if p.suffix[1:].isdigit()}
        assert len(tiles) >= 2 and second in tiles
        for path in tiles:
            validate_tile(path)
        print('Durable tiles', len(tiles), flush=True)
        record = dict(seconds=elapsed, tiles=len(tiles), bytes=sum(p.stat().st_size for p in tiles))
        write(root/'interrupted.json', record)

        def run(name, args, expected=0):
            try:
                return measure(cli, tmp, name, args, expected)
            finally:
                if (tmp/(name+'.log')).exists():
                    (tmp/(name+'.log')).rename(root/(name+'.log'))

        def refuse(name, args):
            run(name, args, 1)
            assert 'matching source' in (root/(name+'.log')).read_text()
            assert not (tmp/'resumed.fit').exists()

        swapped = cmd.copy()
        swapped[-1], swapped[-2] = swapped[-2], swapped[-1]
        refuse('reordered', swapped)
        changed(copy, lambda: refuse('source-byte', cmd))
        changed(second, lambda: refuse('tile-byte', cmd))
        assert sha(copy) == original[i]
        retry, peak = run('retry', cmd)
        assert sha(tmp/'resumed.fit') == good
        run('reopen', ['info', 'resumed.fit'])
        run('collision', cmd, 1)
        assert sha(tmp/'resumed.fit') == good
        cmd[3] = 'repeat.fit'
        replay, _ = run('repeat', cmd)
        assert sha(tmp/'repeat.fit') == good and sha(warm) == good
        assert all(sha(p) == digest for p, digest in tiles.items())
        complete = sum(p.stat().st_size for p in tmp.glob(check+'*'))
        assert [sha(p) for p in files] == original
        record.update(retry=retry, peak=peak, replay=replay, sha256=good, checkpoint_bytes=complete)
        write(root/'recovery.json', record)
        print('Verified retry, repeat and collision', good, flush=True)
    return record


def siril_bad(siril, folder, reference):
    folder.mkdir()
    recipe = ['requires 1.4.0', 'setcpu 1', 'load cut.fit', 'save absent']
    bad_fits(folder, reference, dslr.siril_cmd(siril, folder, recipe), folder/'absent.fit')


def dslr_crash(cli, siril, sources, warm, root):
    root.mkdir()
    master = warm/'average.fit'
    reference = dslr.identity(master)
    siril_bad(siril, root/'bad', master)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp)
        group = dslr.copies(sources, stage)
        work = stage/'work'
        work.mkdir()
        images = dslr.paths(group)
        before = list(map(sha, images))
        timed(root/'calibrate.log', stage, dslr.siril_cmd(siril, stage, dslr.preprocessing(group)))
        calibrated = sorted(work.glob('pp_trim_light_*.fit'))
        assert len(calibrated) == len(sources['light'])
        out = stage/'register'
        out.mkdir()
        for i, p in enumerate(calibrated, 1):
            assert p.name == f'pp_trim_light_{i:05}.fit'
            p.rename(out/f'light_{i:05}.fit')
        shutil.rmtree(work)
        command = dslr.siril_cmd(siril, out, dslr.SETTINGS+dslr.STACK)

        def ready():
            return any(p.stat().st_size >= 3*5616*3744*4 for p in out.glob('r_light_*.fit'))

        duration = interrupt(command, out, root, ready, out/'average.fit')
        assert list(map(sha, images)) == before
        record = dict(seconds=duration, partial=dslr.footprint(out),
                      registered=len(list(out.glob('r_light_*.fit'))))
        write(root/'interrupted.json', record)
    # Start clean. Never interpret a partially-written Siril sequence as resumable.
    result = dslr.reduce(cli, siril, sources, root/'fresh', 'siril')
    assert result['pixels'] == reference['pixels'] and result['order'] == reference['order']
    assert sha(master) == reference['sha256']
    record.update(retry=result['startup_to_reopen'], pixels=result['pixels'])
    write(root/'recovery.json', record)
    print('Verified fresh retry', result['pixels'], flush=True)


def m31(opt):
    files = dslr.sample(opt.raw, opt.biases)
    manifest = json.loads((opt.lab/'inputs.json').read_text())
    assert manifest == json.loads((Path(__file__).resolve().parents[1]/'tracking/m31-inputs.json').read_text())
    assert json.loads((opt.lab/'setup.json').read_text()) == dict(
        cli=sha(opt.cli), siril=sha(opt.siril), incompatible=[])
    dslr.checked(files, manifest)
    sources = dslr.accepted(files)
    warm = opt.lab/'pairs/warm'/opt.engine
    reference = json.loads((warm/'result.json').read_text())
    assert sha(warm/'average.fit') == reference['sha256']
    try:
        if opt.engine == 'siril':
            dslr_crash(opt.cli, opt.siril, sources, warm, opt.out)
        else:
            with tempfile.TemporaryDirectory(dir=opt.out.parent) as tmp:
                folder = Path(tmp)
                timed(folder/'trim.log', folder,
                      [opt.cli, 'batch', folder, '{name}.fits', 'trimsec', '--', *dslr.paths(sources)])
                group = dslr.tiles(folder, sources)
                dslr.verify_trim(sources, group)
                blood(opt.cli, dslr.paths(group), dslr.roles(group), warm/'average.fit', opt.out)
    finally:
        dslr.checked(files, manifest)
        print('Original inputs unchanged')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('engine', choices=['blood', 'siril'])
    for key in ('cli', 'siril', 'raw', 'biases', 'lab', 'out'):
        arg.add_argument(key, type=lambda s: Path(s).resolve())
    m31(arg.parse_args())
