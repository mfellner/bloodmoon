"""Audit the recorded Didymos reductions, then bind the unseen rp trial to them."""
import argparse
import json
from pathlib import Path

from apophis_bench import assessment
import didymos_workflow as workflow
from dslr import sha
from flip_siril import write


HERE = Path(__file__).resolve()
TRACK = HERE.parents[1]/'tracking'
LOCK = TRACK/'didymos-lock.json'
DEVELOPMENT = TRACK/'didymos-development.json'


def sealed(cli, siril):
    scripts = workflow.scripts()
    assert len(scripts) == 48
    return dict(cli=sha(cli), siril=sha(siril), scripts=scripts, audit=sha(HERE),
                inputs=sha(TRACK/'didymos-inputs.json'), sky=sha(TRACK/'didymos-sky.json'),
                development=sha(DEVELOPMENT))


def restart(folder, pair):
    if pair is None:
        blocked = workflow.read(folder/'blocked.json')
        assert blocked == dict(blocked='no paired run')
        return blocked
    result = {}
    for name in workflow.ENGINES:
        warm = pair[name]['warm']
        if not warm['produced']:
            blocked = workflow.read(folder/(name+'-blocked.json'))
            assert blocked == dict(blocked=warm['failure'])
            result[name] = blocked
            continue
        base = folder/name
        retry = workflow.read(base/'recovery.json')
        partial = workflow.read(base/'interrupted.json')
        assert all(retry[key] == v for key, v in partial.items())
        assert retry['seconds'] > 0 and retry['retry'] > 0
        if name == 'blood':
            assert retry['sha256'] == warm['sha256']
            assert retry['tiles'] >= 2 and retry['replay'] > 0
            assert retry['checkpoint_bytes'] >= retry['bytes'] > 0
            for key in ('collision','source-byte','tile-byte','reordered','bad','reopen'):
                assert (base/(key+'.log')).exists()
        else:
            assert retry['pixels'] == warm['pixels']
            trial = workflow.read(base/'fresh/result.json')
            assert trial['produced'] and trial['pixels'] == retry['pixels']
            assert trial['order'] == warm['order'] and trial['startup_to_reopen'] == retry['retry']
            assert (base/'bad/bad.log').exists()
        result[name] = retry
    return result


def compare(folder, motion, quality):
    assert quality['ids'] == motion['ids'] and quality['identity_failures'] == motion['reference_failures']
    pairs, retries = {}, {}
    for method in ('unaligned','tracked'):
        tracked = method == 'tracked'
        blocked = tracked and 'blocked' in motion
        scored = quality['cases'][method]
        pair = None if blocked else workflow.read(folder/method/'paired.json')
        if blocked:
            assert scored == dict(blocked=motion['blocked'])
            assert not (folder/method).exists()
        else:
            for name in workflow.ENGINES:
                job = scored[name]
                data = pair[name]
                warm = data['warm']
                assert data == workflow.outcome([warm,*data['trials']])
                assert job['produced'] == warm['produced'] and job['assisted'] == warm['assisted']
                repeatable = data['completed'] == 5 and data['distinct_pixels'] == 1 and warm['produced']
                assert repeatable == job['repeatable'] == ('startup_to_reopen' in data)
                assert job['checks'] == assessment(job, tracked)
                if job['produced'] and 'sampling' not in job['score']:
                    assert name == 'siril' and tracked and job['score']['unit'] == 'unknown'
                    assert not job['score']['comparable'] and not job['checks']['reference_samples']
                if job['produced'] and 'sampling' in job['score']:
                    sample = job['score']['sampling']
                    assert sample['complete']+sample['partial'] == 4096*4096
                    assert sample['exact']+sample['over_one'] <= 4096*4096
                    assert sample['lost_negative'] <= sample['expected_negative']
                    assert not (tracked and motion['reference_failures'] and job['checks']['position'])
            pairs[method] = pair
        retries[method] = restart(folder/'recovery'/method, pair)
    return dict(motion=motion, quality=quality, pairs=pairs, recovery=retries)


def record(cli, siril, cache, band, receipts, root):
    files, positions = workflow.validate(cli, cache, band, receipts)
    protocol = workflow.protocol(cli, siril, files, positions, receipts)
    workflow.locked(root/'protocol.json', protocol, False)
    artifacts = {}
    for stage in ('quality','recovery'):
        path = root/(stage+'.json')
        workflow.locked(path, workflow.stage_files(root, stage), False)
        artifacts[stage] = sha(path)
    reports, trials, results = {}, {}, {}
    for folder, sources, frames in workflow.selections(files, positions, root):
        reports[folder.name] = workflow.controls(folder, sources, frames, positions, cli)
        trials[folder.name] = workflow.pairs(cli, siril, sources, folder, sha(root/'protocol.json'), False)
        results[folder.name] = compare(folder, workflow.read(folder/'reports/motion.json'),
                                      workflow.read(folder/'quality.json'))
    workflow.locked(root/'reports.json', reports, False)
    workflow.locked(root/'trials.json', trials, False)
    result = dict(protocol=protocol, positions=positions['summary'], receipt_audit=sha(HERE),
                  ingest=workflow.read(receipts['cli']), trials=sha(root/'trials.json'),
                  artifacts=artifacts, **results)
    for stage, digest in artifacts.items():
        path = root/(stage+'.json')
        assert sha(path) == digest
        workflow.locked(path, workflow.stage_files(root, stage), False)
    assert protocol == workflow.protocol(cli, siril, files, positions, receipts)
    plain = json.dumps(result, allow_nan=False)
    assert not any(t in plain for t in ('/Users/', '/private/', '/tmp/', '://', '@'))
    return result


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('stage', choices=['development','freeze','check','validation'])
    for k in ('cli','siril','cache'):
        arg.add_argument(k, type=Path)
    arg.add_argument('evidence', nargs='*', type=Path, help='detectors, ingest, positions, trial root, output')
    a = arg.parse_args()
    if a.stage == 'freeze':
        assert not a.evidence and not LOCK.exists()
        assert not (a.cache/'rp').exists() or not any((a.cache/'rp').iterdir())
        evidence = workflow.read(DEVELOPMENT)
        stamp = sealed(a.cli, a.siril)
        assert evidence['protocol']['band'] == 'w' and evidence['receipt_audit'] == stamp['audit']
        assert all(evidence['protocol'][k] == stamp[k] for k in ('scripts','cli','siril'))
        assert set(evidence['full']['recovery']) == set(evidence['gap']['recovery']) == {'unaligned','tracked'}
        write(LOCK, stamp)
    if a.stage != 'development':
        assert sealed(a.cli, a.siril) == workflow.read(LOCK)
        print('Reserved protocol', sha(LOCK))
    if a.stage in ('development','validation'):
        detectors, ingest, positions, root, out = a.evidence
        receipts = dict(detectors=detectors, cli=ingest, positions=positions)
        band = 'w' if a.stage == 'development' else 'rp'
        result = record(a.cli, a.siril, a.cache, band, receipts, root)
        write(out, result)
        print('Verified receipts', band, sha(out))
        print('Reference failures', result['positions']['failures'])
        for name in ('full','gap'):
            print(name, {k:{e:v['completed'] for e,v in item.items()}
                         for k,item in result[name]['pairs'].items()})


if __name__ == '__main__':
    main()
