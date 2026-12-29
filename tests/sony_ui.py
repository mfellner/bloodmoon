"""Check a verified Sony sensor in headless Mac Develop, with scripted save replies."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from astropy.io import fits
from PIL import Image

from sutherland_ui import build


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def run(binary, file, folder, size=None):
    home = folder/'home'
    home.mkdir(exist_ok=True)
    view = folder/('view.png' if size else file.suffix.lower()+'.png')
    args = [binary, file]
    if not size:
        args = [binary, 'gui', file, '--panel=light']
    args.extend(['--headless-render', view, '--frames', '3'])
    if size:
        args.append(size)
    subprocess.run(args, cwd=folder, env={**os.environ, 'HOME':str(home)},
                   timeout=240, check=True, stdout=subprocess.DEVNULL)
    with Image.open(view) as pic:
        width, height = (760,590) if size == '--compact' else (1170,800)
        assert pic.size == (2*width, 2*height), pic.size
        # Central part of the photograph, excluding title, bars and inspector.
        cx, cy = width-318, height+40
        pixels = np.asarray(pic.crop((cx-300,cy-212,cx+300,cy+212)).convert('RGB')).copy()
        assert pixels.std() > 0
        return pixels


def verify(cli, source, check, trial):
    record = json.loads((check/'check.json').read_text())
    master = check/'detector.fit'
    assert sha(source) == record['input'] and sha(cli) == record['cli']
    assert sha(master) == record['output']
    with tempfile.TemporaryDirectory() as work:
        root = Path(work).resolve()
        if trial is None:
            build(root/'host', template='sony_ui.blood.in')
            trial = root/'host/trial'
        sensor = run(cli,source,root)
        reopen = run(cli,master,root)
        assert np.array_equal(sensor, reopen)
        print('Matched Mac previews',sensor.shape[0]*sensor.shape[1],flush=True)
        for size in ('--compact','--default'):
            folder = root/size
            folder.mkdir()
            with source.open('rb') as f:
                (folder/'broken.arw').write_bytes(f.read(4096))
            run(trial,source,folder,size)
            # Mac writes the chosen source in a HISTORY card. Require the exact
            # same remaining header and every float32 word from the CLI.
            original, meta = fits.getdata(folder/'original.fits',header=True,memmap=True)
            assert 'source 1   bin 1   channel 0' in str(meta['HISTORY'])
            del meta['HISTORY']
            assert meta == fits.getheader(master)
            assert np.array_equal(original.view('>u4'), fits.getdata(master,memmap=True).view('>u4'))
            cropped, h = fits.getdata(folder/'processed.fits',header=True)
            assert 'source 2   bin 1   channel 0' in str(h['HISTORY'])
            assert cropped.shape == (4000, 6000) and h['BAYERPAT'] == 'RGGB'
            assert np.array_equal(cropped,fits.getdata(master,memmap=True)[12:4012,12:6012])
            assert {p.name for p in folder.iterdir()} == {
                'home','broken.arw','original.fits','processed.fits','view.png'}
            print(size,'exact original, edited, undo, redo, cancel, recovery and reopen',flush=True)
    assert sha(source) == record['input'] and sha(master) == record['output']


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for name in ('cli','source','check'):
        arg.add_argument(name, type=Path)
    arg.add_argument('--trial',type=Path)
    a = arg.parse_args()
    verify(a.cli.resolve(),a.source.resolve(),a.check.resolve(),a.trial.resolve() if a.trial else None)
