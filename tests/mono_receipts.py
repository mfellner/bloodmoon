"""Synthetic negative test for the narrowband driver, no real reductions."""
from pathlib import Path
import tempfile
from unittest.mock import patch
import sys

from dslr import sha
from flip_siril import write
import mono_night as night


def incomplete(lab):
    # Simulate the point after setup, before the initial audit commits.
    marker = lab/'synthetic'
    marker.write_bytes(b'header control')
    setup = dict(split='development', cli=sha(marker), siril=sha(marker),
                 receipt=sha(marker), plan=sha(night.ngc896.PLAN), sha256=[sha(marker)],
                 scripts=night.script_hashes())
    write(lab/'setup.json', setup)
    args = ['mono_night.py', 'paired', str(marker), str(marker), str(lab), str(marker), str(lab)]
    group = {'L': [marker]}
    with patch.object(sys, 'argv', args), patch.object(night, 'verify_sources', return_value=(group, [])), \
            patch.object(night, 'paired', side_effect=AssertionError('Started without a completed audit')):
        try:
            night.main()
        except FileNotFoundError as e:
            assert Path(e.filename).name == 'complete.json'
        else:
            raise AssertionError('Missing audit accepted')
    assert not (lab/'pairs').exists()
    print('Stopped before measurements when the first audit was interrupted')


def changed(lab):
    # Exercise the actual hash reader with synthetic registration records.
    audit = lab/'audit'
    audit.mkdir()
    for name in ('blood', 'siril'):
        (audit/name).mkdir()
        write(audit/name/'result.json', {})
    write(audit/'integrity.json', [])
    report = audit/'registration.csv'
    report.write_bytes(b'1,reference\n2,matched\n')
    write(audit/'complete.json', night.audit_state(lab))
    report.write_bytes(b'1,reference\n2,omitted\n')
    try:
        night.require_audit(lab)
    except AssertionError as issue:
        assert 'changed detector audit' in str(issue)
    else:
        raise AssertionError('Changed registration report accepted')
    print('Changed registration report rejected')

    pairs = lab/'pairs'
    summary = {}
    for name in ('blood', 'siril'):
        trials = []
        for label in ('warm', '1', '2', '3', '4', '5'):
            dest = pairs/label/name
            dest.mkdir(parents=True)
            row = dict(pixels='control')
            if name == 'siril':
                seq = dest/'pp_light_.seq'
                seq.write_bytes(b'I 1 1\n')
                row['sequence'] = sha(seq)
            write(dest/'result.json', row)
            trials.append(row)
        summary[name] = dict(warm=trials[0], trials=trials[1:], distinct_pixels=1)
    write(pairs/'paired.json', summary)
    with patch.object(night, 'verify_master', side_effect=lambda p: summary[p.name]['warm']):
        night.require_pairs(lab)
        seq.write_bytes(b'I 1 0\n')
        try:
            night.require_pairs(lab)
        except AssertionError:
            print('Changed Siril selection rejected')
        else:
            raise AssertionError('Changed Siril selection accepted')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as tmp:
        incomplete(Path(tmp))
        changed(Path(tmp))
