"""Run the predeclared full and gapped Didymos reductions on unchanged PDS inputs."""
import argparse
import ast
import json
from pathlib import Path

from apophis_motion import subsets
from apophis_positions import assess
import didymos_files
import didymos_trial
from dslr import sha
from flip_siril import write
from sinistro_workflow import outcome

ENGINES = ('blood', 'siril')


def read(path):
    return json.loads(path.read_bytes())


def scripts():
    # Bind local helper imports too. No package or user paths in the receipt.
    here = Path(__file__).resolve().parent
    modules = ('workflow','controls','trial_checks','workflow_checks','cli')
    queue = [here/f'didymos_{k}.py' for k in modules]
    found = {}
    while queue:
        path = queue.pop()
        if path.name in found:
            continue
        found[path.name] = sha(path)
        for node in ast.walk(ast.parse(path.read_bytes())):
            if isinstance(node, ast.Import):
                modules = [n.name for n in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules = [node.module]
            else:
                continue
            for key in modules:
                candidate = here/(key+'.py')
                if candidate.is_file():
                    queue.append(candidate)
    return dict(sorted(found.items()))


def validate(cli, cache, band, receipts):
    files = didymos_files.sources(cache, band, receipts['detectors'])
    rows = read(receipts['detectors'])
    audit = read(receipts['cli'])
    pos = read(receipts['positions'])
    assert pos['receipt'] == sha(receipts['detectors'])
    assert pos['band'] == band == audit['band'] and audit['cli'] == sha(cli)
    assert len(files) == len(rows) == 33
    assert audit['samples'] == sum(r['samples'] for r in rows) == 33*4096*4096
    assert audit['negative'] == sum(r['negative'] for r in rows)
    for i, (r, a, f) in enumerate(zip(rows, audit['frames'], pos['frames'], strict=True)):
        assert a['source'] == r['sha256'] and a['number'] == r['number'] == f['id']
        assert a['samples'] == r['samples'] and a['negative'] == r['negative']
        assert a['controls'] == (i == 0) and len(a['output']) == 64
    assert [issue for f in pos['frames'] for issue in assess(f)] == pos['failures']
    assert pos['summary']['failures'] == pos['failures']
    return files, pos


def protocol(cli, siril, files, positions, receipts):
    assert len(files) == len(positions['frames']) and len(files) >= 6
    assert all(not p.is_symlink() and not p.stat().st_mode & 0o222 for p in files)
    assert len({p.resolve() for p in files}) == len(files)
    assert positions == read(receipts['positions'])
    ids = [frame['id'] for frame in positions['frames']]
    assert ids == sorted(set(ids))
    assert all(i in ids for i, _ in positions['failures'])
    return dict(cli=sha(cli), siril=sha(siril), inputs=list(map(sha,files)),
                band=positions['band'], ids=ids, scripts=scripts(),
                receipts={name:sha(path) for name,path in receipts.items()})


def selections(files, positions, root):
    for name, ids in subsets(len(files)).items():
        yield root/name, [files[i] for i in ids], [positions['frames'][i] for i in ids]


def controls(folder, files, frames, positions, cli):
    base = folder/'reports'
    row = read(base/'motion.json')
    assert row['cli'] == sha(cli) and row['inputs'] == list(map(sha,files))
    assert row['ids'] == [r['id'] for r in frames]
    assert row['reference_failures'] == [v for v in positions['failures'] if v[0] in row['ids']]
    outputs = {'motion.json':sha(base/'motion.json')}
    if 'blocked' not in row:
        assert set(row['methods']) == {'utc_constant','ordinal_constant','utc_refined','ordinal_refined'}
        for name, item in row['methods'].items():
            csv = base/f'track-{name}.csv'
            if not item['status']:
                assert sha(csv) == item['csv']
                outputs[csv.name] = item['csv']
            else:
                assert not csv.exists() and not item['passed']
    else:
        assert not row['methods']
    return outputs


def locked(path, data, create):
    if create and not path.exists():
        write(path,data)
    assert read(path) == data, path.name


def pairs(cli, siril, files, folder, protocol_sha, create):
    report = folder/'reports/motion.json'
    motion = read(report)
    methods = [('unaligned',None)]
    if 'blocked' not in motion:
        methods.append(('tracked',motion['methods']['utc_refined']['option']))
    evidence = {}
    for method, option in methods:
        root = folder/method
        if create:
            root.mkdir(exist_ok=True)
        record = dict(protocol=protocol_sha, motion=sha(report), inputs=list(map(sha,files)),
                      option=option, cli=sha(cli), siril=sha(siril))
        locked(root/'lock.json',record,create)
        measured = {engine:[] for engine in ENGINES}
        for i in range(6):
            label = str(i) if i else 'warm'
            trial = root/label
            if create:
                trial.mkdir(exist_ok=True)
            for engine in (ENGINES if i%2 else ENGINES[::-1]):
                dest = trial/engine
                path = dest/'result.json'
                proof = dict(run=sha(root/'lock.json'), engine=engine, slot=label)
                if create and not path.is_file():
                    assert not dest.exists(), 'Preserve the interrupted attempt'
                    assert [sha(cli),sha(siril)] == [record['cli'],record['siril']]
                    assert list(map(sha,files)) == record['inputs']
                    print(folder.name, method, label, engine, flush=True)
                    didymos_trial.reduce(cli,siril,files,dest,engine,option,warm=not i,provenance=proof)
                    assert list(map(sha,files)) == record['inputs']
                row = read(path)
                assert row['provenance'] == proof
                assert row['option'] == option and row['assisted'] == bool(option and engine=='siril')
                assert not row.get('published_despite_failure',False)
                assert row['launches'] == len(row['steps']) >= 1
                if row['produced'] and not i:
                    assert sha(dest/'average.fit') == row['sha256']
                measured[engine].append(row)
                evidence[str(path.relative_to(folder))] = sha(path)
        summary = {k:outcome(v) for k,v in measured.items()}
        locked(root/'paired.json',summary,create)
        evidence[method+'/paired.json'] = sha(root/'paired.json')
        evidence[method+'/lock.json'] = sha(root/'lock.json')
        if create:
            for name, item in summary.items():
                print(method, name, item['completed'], item.get('startup_to_reopen'), flush=True)
    return evidence


def stage_files(root, action):
    assert action in ('quality','recovery')
    records = {}
    for name in ('full','gap'):
        folder = root/name
        files = [folder/'quality.json'] if action == 'quality' else sorted((folder/'recovery').rglob('*.json'))
        assert files
        for p in files:
            assert p.is_file() and not p.is_symlink()
            records[str(p.relative_to(root))] = sha(p)
    return dict(protocol=sha(root/'protocol.json'), trials=sha(root/'trials.json'), records=records)


def execute(action, cli, siril, files, positions, receipts, root):
    assert action in ('reports','paired','quality','recovery')
    def stamp():
        return protocol(cli, siril, files, positions, receipts)
    fixed = stamp()
    if action == 'reports':
        root.mkdir()
    locked(root/'protocol.json',fixed,action=='reports')
    trials = list(selections(files,positions,root))
    evidence = {}
    for folder, sources, frames in trials:
        if action == 'reports':
            folder.mkdir()
            didymos_trial.reports(cli,sources,frames,positions['failures'],folder/'reports')
        evidence[folder.name] = controls(folder,sources,frames,positions,cli)
    assert fixed == stamp()
    locked(root/'reports.json',evidence,action=='reports')
    if action == 'reports':
        return
    records = {folder.name:pairs(cli,siril,sources,folder,sha(root/'protocol.json'),action=='paired')
               for folder,sources,_ in trials}
    assert fixed == stamp()
    locked(root/'trials.json',records,action=='paired')
    for folder,sources,frames in trials:
        if action == 'quality':
            from didymos_quality import compare
            compare(sources,frames,positions,folder)
        if action == 'recovery':
            from didymos_recovery import check
            check(cli,siril,sources,folder)
    assert fixed == stamp()
    if action in ('quality','recovery'):
        locked(root/(action+'.json'), stage_files(root, action), True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('action',choices=['reports','paired','quality','recovery'])
    arg.add_argument('band',choices=['w','rp'])
    for k in ('cli','siril','cache','detectors','ingest','positions','root'):
        arg.add_argument(k,type=Path)
    a = arg.parse_args()
    receipts = dict(detectors=a.detectors,cli=a.ingest,positions=a.positions)
    files, positions = validate(a.cli,a.cache.resolve(),a.band,receipts)
    execute(a.action,a.cli.resolve(),a.siril.resolve(),files,positions,receipts,a.root.resolve())
