"""Measure session verification cost with all 420 Holomon files."""
import argparse
import json
from pathlib import Path
import re
from statistics import median
import subprocess
import tempfile
import time

from duration import list_text
import observing
from stream_inputs import sha


def run(cli, selection, files, expected, folder):
    target = folder/'result.fit'
    start = time.monotonic()
    p = subprocess.run(['/usr/bin/time', '-l', cli, 'session', 'stack', selection, target,
                        *reversed(files)], capture_output=True, timeout=600, cwd=folder)
    elapsed = time.monotonic()-start
    assert p.returncode == 0, p.stderr[:200]
    peak = int(re.search(rb'(\d+)\s+maximum resident set size', p.stderr)[1])
    assert sha(target) == expected
    subprocess.run([cli, 'info', target], capture_output=True, check=True, timeout=30, cwd=folder)
    assert not list(folder.glob('.blood-tmp-*'))
    size = target.stat().st_size
    target.unlink()
    return dict(seconds=elapsed, peak_bytes=peak, output_bytes=size, sha256=expected)


def compare(prior, current, raw, expected, out, folder):
    files = observing.verify(raw)
    rows = json.loads((observing.ROOT/'tracking/holomon.json').read_text())
    assert len(files) == len(rows) == 420
    flags = [('on' if r[5] == 60 else 'off') if r[2].startswith('L') else 'on'+r[2][0]
             for r in rows]
    assert flags.count('on') == 353 and flags.count('off') == 52
    doc = list_text(files, flags, 53, 52)
    source = folder/'night.bmoon'
    source.write_text(json.dumps(doc))
    saved = sha(source)
    binaries = dict(prior=prior, current=current)
    identities = {k: sha(f) for k, f in binaries.items()}
    assert identities['prior'] != identities['current']
    data = dict(binaries=identities, source_bytes=sum(p.stat().st_size for p in files), runs=[])
    digest = sha(expected)
    # One warm-up, then five paired observations in alternating order.
    for i in range(6):
        order = list(binaries)[::1 if i%2 else -1]
        for key in order:
            sample = run(binaries[key], source, files, digest, folder)
            print(i, key, round(sample['seconds'], 4), sample['peak_bytes'], flush=True)
            data['runs'].append(dict(build=key, pair=i, **sample))
            assert sha(source) == saved
    assert observing.verify(raw) == files and sha(expected) == digest
    assert identities == {k: sha(f) for k, f in binaries.items()}
    with out.open('x') as f:
        json.dump(data, f, indent=2)
        f.write('\n')
    ratios = {}
    for measure in ['seconds', 'peak_bytes']:
        middles = {}
        for key in binaries:
            values = [r[measure] for r in data['runs'] if r['build'] == key and r['pair']]
            assert len(values) == 5
            middles[key] = median(values)
        ratios[measure] = middles['current']/middles['prior']
        print(measure, middles, ratios[measure], flush=True)
    assert max(ratios.values()) <= 1.10, ratios


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for key in ['prior','current','raw','reference','output']:
        arg.add_argument(key, type=Path)
    a = arg.parse_args()
    assert not a.output.exists()
    with tempfile.TemporaryDirectory() as work:
        compare(a.prior.resolve(), a.current.resolve(), a.raw.resolve(), a.reference.resolve(),
                a.output.resolve(), Path(work))
