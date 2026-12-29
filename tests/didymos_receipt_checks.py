"""Audit only disposable receipts. No measurements from this test are field evidence."""
import json
from pathlib import Path
import tempfile

from didymos_receipt import compare, restart, workflow
from didymos_workflow_checks import refuses
from flip_siril import write


def stage_guard(root):
    root.mkdir()
    for name in ('protocol','trials'):
        write(root/(name+'.json'), {})
    for split in ('full','gap'):
        (root/split/'recovery').mkdir(parents=True)
        for name in ('quality.json','recovery/recovery.json'):
            write(root/split/name, dict(split=split))
    for stage, name in (('quality','quality.json'),('recovery','recovery/recovery.json')):
        path = root/(stage+'.json')
        workflow.locked(path,workflow.stage_files(root,stage),True)
        a,b = (root/split/name for split in ('full','gap'))
        a.write_bytes(b.read_bytes())
        refuses(lambda:workflow.locked(path,workflow.stage_files(root,stage),False))


def check(root):
    stage_guard(root/'stages')
    assert len(workflow.scripts()) == 48
    (root/'unaligned').mkdir()
    log = root/'recovery/unaligned'
    log.mkdir(parents=True)
    (log/'blood').mkdir()
    (log/'siril/fresh').mkdir(parents=True)
    (log/'siril/bad').mkdir()
    for key in ('collision','source-byte','tile-byte','reordered','bad','reopen'):
        (log/'blood'/(key+'.log')).touch()
    (log/'siril/bad/bad.log').touch()
    warm = dict(produced=True, assisted=False, sha256='fit', pixels='samples', order=None,
                startup_to_reopen=5, rss=1, storage=dict(logical=2, allocated=3))
    write(log/'siril/fresh/result.json', warm)
    for name in ('blood','siril'):
        partial = dict(seconds=1)
        if name == 'blood':
            partial.update(tiles=2, bytes=42)
            finished = dict(sha256='fit', checkpoint_bytes=100, replay=2)
        else:
            finished = dict(pixels='samples')
        write(log/name/'interrupted.json', partial)
        write(log/name/'recovery.json', dict(**partial, retry=5, **finished))
    pair = {e:workflow.outcome([warm]*6) for e in workflow.ENGINES}
    write(root/'unaligned/paired.json', pair)
    blocked = root/'recovery/tracked'
    blocked.mkdir()
    write(blocked/'blocked.json', dict(blocked='no paired run'))
    motion = dict(ids=[1,2], blocked='unverified endpoint', reference_failures=[[1,'uncertain']])
    case = dict(produced=True, assisted=False, repeatable=True,
                checks=dict(repeated=True, scale=True, reference_samples=True, negative=True),
                score=dict(comparable=True, sampling=dict(over_one=0, exact=4096**2, complete=4096**2,
                           partial=0, expected_negative=2, lost_negative=0)))
    quality = dict(ids=motion['ids'], identity_failures=motion['reference_failures'],
                   cases=dict(tracked=dict(blocked=motion['blocked']), unaligned=dict(blood=case, siril=case)))
    result = compare(root, motion, quality)
    assert 'tracked' not in result['pairs']
    assert result['recovery']['tracked']['blocked'] == 'no paired run'
    for k in ('sha256','pixels'):
        warm[k] += 'x'
        refuses(lambda:restart(log, pair))
        warm[k] = warm[k][:-1]
    file = root/'unaligned/paired.json'
    original = file.read_bytes()
    item = workflow.read(file)
    item['blood']['completed'] = 4
    file.write_text(json.dumps(item))
    refuses(lambda:compare(root, motion, quality))
    file.write_bytes(original)
    prior = case['score'].pop('sampling')
    refuses(lambda:compare(root, motion, quality))
    case['score']['sampling'] = prior
    case['score']['sampling']['lost_negative'] = 1
    refuses(lambda:compare(root, motion, quality))
    case['score']['sampling']['lost_negative'] = 0
    quality['identity_failures'] = []
    refuses(lambda:compare(root, motion, quality))
    quality['identity_failures'] = motion['reference_failures']
    (log/'blood/tile-byte.log').unlink()
    refuses(lambda:compare(root, motion, quality))
    print('Blocked endpoints preserved. Warm file and pixel changes, lost negative, omitted failure and missing refusal rejected.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as work:
        check(Path(work))
