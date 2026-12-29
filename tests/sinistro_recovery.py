"""Interrupt calibrated motion and verify retries outside the paired measurements."""
import json
from pathlib import Path
import tempfile

from astropy.io import fits

from dslr import sha
from dslr_night import footprint, paths, siril_cmd
from flip_siril import write
import paired_recovery as recovery
from sinistro_trial import MASTERS, prepare, reduce, roles, stage


def siril_retry(cli, siril, group, prior, root):
    root.mkdir()
    option = prior['option']
    recovery.siril_bad(siril, root/'bad', group['L'][0])
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        folder = Path(tmp)
        local = stage(folder, group)
        before = list(map(sha, paths(local)))
        original = footprint(folder)
        cmd = siril_cmd(siril, folder, prepare(local, option))
        h = fits.getheader(local['L'][0])
        length = 4*h['NAXIS1']*h['NAXIS2']

        def ready():
            return any(p.stat().st_size >= length for p in folder.glob('pp_light_*.fit'))

        elapsed = recovery.interrupt(cmd, folder, root, ready, folder/'average.fit')
        assert list(map(sha, paths(local))) == before
        saved = footprint(folder)
        report = dict(seconds=elapsed, partial={k: saved[k]-original[k] for k in saved},
                      calibrated=len(list(folder.glob('pp_light_*.fit'))))
        write(root/'interrupted.json', report)
    result = reduce(cli, siril, group, root/'fresh', 'siril', option)
    assert result['pixels'] == prior['pixels'] and result['order'] == prior['order']
    report.update(retry=result['startup_to_reopen'], pixels=result['pixels'])
    write(root/'recovery.json', report)
    print('Siril fresh retry verified', result['pixels'])


def interrupt_case(cli, siril, group, folder):
    original = list(map(sha, paths(group)))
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
                recovery.blood(cli, paths(group), roles(group), warm, dest/name,
                               masters=[MASTERS], align=prior['option'])
            else:
                siril_retry(cli, siril, group, prior, dest/name)
            assert sha(warm) == prior['sha256']
            assert list(map(sha, paths(group))) == original
