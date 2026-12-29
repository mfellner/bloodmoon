"""Interrupt only direct private test children. Never modify a source observation."""
import json
from pathlib import Path
import tempfile

from astropy.io import fits
import numpy as np

from apophis_bench import measure
from didymos_trial import reduce, siril_apply, siril_start, stage
from dslr import sha
from dslr_night import footprint, timed
from flip_siril import write
from lco import measure as step
import paired_recovery as recovery


def resume(cli, sources, prior, warm, root):
    root.mkdir()
    option = [prior['option']] if prior['option'] else []
    good = prior['sha256']
    assert sha(warm) == good
    check = 'night.bmresume'
    base = ['resume', 'mean', check, 'resumed.fit', *option]
    recovery.bad_fits(root, sources[0], [cli, *base, 'cut.fit', *sources[1:]], root/'resumed.fit')
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        folder = Path(tmp)
        local = stage(folder, {'L': sources})['L']
        before = list(map(sha, local))
        cmd = [*base, *local]
        dest = folder/'resumed.fit'
        second = folder/f'{check}.tile.{min(131072, 2097152//len(local))}'
        elapsed = recovery.interrupt([cli, *cmd], folder, root, second.is_file, dest)
        tiles = {p: sha(p) for p in folder.glob(check+'.tile.*') if p.suffix[1:].isdigit()}
        assert len(tiles) >= 2 and second in tiles
        for path in tiles:
            recovery.validate_tile(path)
        record = dict(seconds=elapsed, tiles=len(tiles), bytes=sum(p.stat().st_size for p in tiles))
        write(root/'interrupted.json', record)

        def run(name, args, expected=0):
            try:
                return step(cli, folder, name, args, expected)
            finally:
                if (folder/(name+'.log')).exists():
                    (folder/(name+'.log')).rename(root/(name+'.log'))

        def refuse(name, args):
            run(name, args, 1)
            assert 'matching source' in (root/(name+'.log')).read_text()
            assert not dest.exists()

        swapped = cmd.copy()
        swapped[-1], swapped[-2] = swapped[-2], swapped[-1]
        refuse('reordered', swapped)
        local[0].chmod(0o600)
        try:
            recovery.changed(local[0], lambda: refuse('source-byte', cmd))
        finally:
            local[0].chmod(0o400)
        recovery.changed(second, lambda: refuse('tile-byte', cmd))
        assert list(map(sha, local)) == before
        retry, peak = run('retry', cmd)
        assert sha(dest) == good
        run('reopen', ['info', dest])
        run('collision', cmd, 1)
        assert sha(dest) == good
        cmd[3] = 'repeat.fit'
        repeat, _ = run('repeat', cmd)
        assert sha(folder/'repeat.fit') == good and sha(warm) == good
        assert all(sha(p) == digest for p, digest in tiles.items())
        assert list(map(sha, sources)) == before == list(map(sha, local))
        complete = sum(p.stat().st_size for p in folder.glob(check+'*'))
        record.update(retry=retry, peak=peak, replay=repeat, sha256=good, checkpoint_bytes=complete)
        write(root/'recovery.json', record)
        print('Replayed checkpoint, verified original', good, flush=True)


def restart(cli, siril, sources, prior, root):
    root.mkdir()
    option = prior['option']
    recovery.siril_bad(siril, root/'bad', sources[0])
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        folder = Path(tmp)
        local = stage(folder, {'L': sources})['L']
        before = list(map(sha, local))
        original = footprint(folder)
        cmd = siril_start(siril, folder, local, option)
        h = fits.getheader(local[0])
        length = 4*h['NAXIS1']*h['NAXIS2']
        if option:
            timed(root/'psf.log', folder, cmd)
            text = (root/'psf.log').read_text(errors='replace')
            xy, missing = measure(text, h['NAXIS2'], len(local))
            assert not missing and np.array_equal(xy, np.asarray(prior['psf']))
            cmd = siril_apply(siril, folder, xy)

        def ready():
            if not option:
                return (folder/'light_.seq').is_file()
            return any(p.stat().st_size >= length for p in folder.glob('r_light_*.fit'))

        elapsed = recovery.interrupt(cmd, folder, root, ready, folder/'average.fit')
        assert list(map(sha, local)) == before == list(map(sha, sources))
        after = footprint(folder)
        record = dict(seconds=elapsed, partial={k: after[k]-original[k] for k in after},
                      registered=len(list(folder.glob('r_light_*.fit'))))
        write(root/'interrupted.json', record)
    new = reduce(cli, siril, sources, root/'fresh', 'siril', option)
    assert new['pixels'] == prior['pixels'] and new['order'] == prior['order']
    record.update(retry=new['startup_to_reopen'], pixels=new['pixels'])
    write(root/'recovery.json', record)
    print('Fresh start verified', new['pixels'], flush=True)


def check(cli, siril, files, folder):
    original = list(map(sha, files))
    root = folder/'recovery'
    root.mkdir()
    for test in ('unaligned', 'tracked'):
        dest = root/test
        dest.mkdir()
        if not (folder/test/'paired.json').exists():
            write(dest/'blocked.json', dict(blocked='no paired run'))
            continue
        paired = json.loads((folder/test/'paired.json').read_bytes())
        for name in ('blood', 'siril'):
            prior = paired[name]['warm']
            if not prior['produced']:
                write(dest/(name+'-blocked.json'), dict(blocked=prior['failure']))
                continue
            assert bool(prior['option']) == (test == 'tracked')
            warm = folder/test/'warm'/name/'average.fit'
            assert sha(warm) == prior['sha256']
            if name == 'blood':
                resume(cli, files, prior, warm, dest/name)
            else:
                restart(cli, siril, files, prior, dest/name)
            assert sha(warm) == prior['sha256'] and list(map(sha, files)) == original
