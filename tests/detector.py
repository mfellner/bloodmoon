"""Calibrate public LCO windows and compare coordinates independently."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from astropy.io import fits
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cli', type=Path)
    parser.add_argument('sources', type=Path)
    args = parser.parse_args()
    cli = args.cli.resolve()
    data = args.sources.resolve()
    manifest = Path(__file__).resolve().parents[1]/'tracking/lco-night.json'
    known = {r['id']: r['sha256'] for r in json.loads(manifest.read_text())}
    keys = [100499186, 100499942, 100494154, 100494298]
    inputs = [data/f'{i}.fits.fz' for i in keys]

    def originals():
        for i, path in zip(keys, inputs):
            assert hashlib.sha256(path.read_bytes()).hexdigest() == known[i]

    originals()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)

        def run(*cmd, reject=False):
            r = subprocess.run([cli, *cmd], cwd=root, text=True, capture_output=True)
            if reject:
                assert r.returncode == 1 and 'detector windows' in r.stderr, r.stderr
                assert not list(root.glob('reject*'))
            else:
                assert r.returncode == 0, r.stderr

        # All three crops have the same size, depth, parity, binning and gain.
        # Only the detector position differs in the negative trial.
        expected = []
        for src, name in zip(inputs, ('a', 'b', 'dark')):
            run('process', src, name+'.fit', 'crop=200,300,96,64')
            raw = fits.getdata(src)[300:364, 200:296].astype('f4')
            crop, h = fits.getdata(root/(name+'.fit'), header=True)
            assert h['BMGRID'] == '9600,6422,200,300,1,2'
            assert h['BMCCDSEC'] == '[1:9600,1:6422]' and 'CCDSEC' not in h
            np.testing.assert_array_equal(raw, crop)
            expected.append(raw)
        run('process', inputs[2], 'east.fit', 'crop=202,300,96,64')
        run('process', inputs[2], 'parent.fit', 'crop=188,266,140,126')
        run('process', 'parent.fit', 'again.fit', 'crop=12,34,96,64')
        run('process', 'dark.fit', 'mirror.fit', 'mirror')
        run('process', 'dark.fit', 'turn.fit', 'rotate=180')
        for other in ['east.fit', 'mirror.fit', 'turn.fit']:
            for flags in [[], ['--masters=median:median:median:night']]:
                run('calibrate', 'LLD', 'mean', 'reject.fit', *flags,
                    '--checkpoint=reject.bmresume', 'a.fit', 'b.fit', other, reject=True)
        a, b, d = expected
        ref = ((a.astype('f8') + b)*.5-d).astype('f4')
        for dark in ['dark.fit', 'again.fit']:
            dest = dark+'.result.fit'
            run('calibrate', 'LLD', 'mean', dest, '--masters=median:median:median:night',
                'a.fit', 'b.fit', dark)
            np.testing.assert_array_equal(fits.getdata(root/dest), ref)
            run('info', dest)
        assert (root/'dark.fit.result.fit').read_bytes() == (root/'again.fit.result.fit').read_bytes()
        print('NGC 1365', ref.size, 'pixels, 6 mismatches refused, direct and nested crops exact')

        # Persist an independent median dark, then calibrate both ways.
        run('process', inputs[3], 'd2.fit', 'crop=200,300,96,64')
        run('stack', 'median', 'combined.fit', 'dark.fit', 'd2.fit')
        master, mh = fits.getdata(root/'combined.fit', header=True)
        assert mh['BMGRID'] == '9600,6422,200,300,1,2' and mh['CCDSUM'] == '1 1'
        assert 'DATE-OBS' not in mh and 'EXPTIME' not in mh
        d2 = fits.getdata(inputs[3])[300:364, 200:296]
        med = np.median(np.stack([d, d2]).astype('f8'), axis=0).astype('f4')
        np.testing.assert_array_equal(master, med)
        run('calibrate', 'LLDD', 'mean', 'inline.fit', 'a.fit', 'b.fit', 'dark.fit', 'd2.fit')
        run('calibrate', 'LLD', 'mean', 'separate.fit', 'a.fit', 'b.fit', 'combined.fit')
        ref = ((a.astype('f8') + b)*.5-med).astype('f4')
        np.testing.assert_array_equal(fits.getdata(root/'separate.fit'), ref)
        assert (root/'inline.fit').read_bytes() == (root/'separate.fit').read_bytes()
        run('stack', 'median', 'mixed.fit', 'dark.fit', 'east.fit')
        assert fits.getheader(root/'mixed.fit')['BMGRID'] == 'MIXED'
        run('calibrate', 'LLD', 'mean', 'reject.fit', 'a.fit', 'b.fit', 'mixed.fit', reject=True)
        run('calibrate', 'LLD', 'mean', 'reject.fit', 'east.fit', 'east.fit', 'combined.fit', reject=True)
        print('Saved dark and corrected light mean exact, 2 unsafe reuses refused')
    originals()


if __name__ == '__main__':
    main()
