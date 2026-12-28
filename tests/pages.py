"""Confirm release workflow provenance and match the Pages payload over HTTPS."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import tarfile
import zipfile


REPOSITORY = 'mfellner/bloodmoon'
BASE = 'https://bloodmoonastro.com'


def gh(endpoint):
    return subprocess.check_output(['gh','api','repos/'+REPOSITORY+'/actions/'+endpoint],timeout=90)


def fetch(path):
    return subprocess.check_output(['curl','-fsSL','--max-time','35','--retry','2',BASE+path],timeout=125)


def verify(run_id,output):
    rev = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    run = json.loads(gh('runs/'+run_id))
    assert run['name']=='Publish Blood Moon' and run['head_sha']==rev
    assert run['conclusion']=='success'
    artifacts = json.loads(gh('runs/'+run_id+'/artifacts'))['artifacts']
    artifact, = [a for a in artifacts if a['name']=='github-pages' and not a['expired']]
    archive = gh('artifacts/'+str(artifact['id'])+'/zip')
    assert 'sha256:'+sha256(archive).hexdigest()==artifact['digest']
    print('Pages',run_id,rev,'archive',artifact['digest'])
    payload = {}
    with zipfile.ZipFile(BytesIO(archive)) as bundle:
        with tarfile.open(fileobj=BytesIO(bundle.read('artifact.tar'))) as files:
            for member in files:
                if member.isdir():
                    continue
                path = Path(member.name)
                assert member.isfile() and '..' not in path.parts and not path.is_absolute()
                key = '/'+path.as_posix().removesuffix('index.html')
                assert key not in payload
                payload[key] = files.extractfile(member).read()
    assert {'/','/docs/','/app/','/host/dom.mjs','/engine.wasm','/editor.wasm'} <= payload.keys()

    match = re.search(rb'data-module="/editor.wasm(\?v=\d+)"',payload['/app/'])
    assert match
    query = match.group(1).decode()
    assert ('/host/dom.mjs'+query).encode() in payload['/app/']

    def compare(key):
        data = fetch(key)
        if data != payload[key]:
            raise RuntimeError(f'{key} live {sha256(data).hexdigest()} vs Pages {sha256(payload[key]).hexdigest()}')
        if key.endswith('/'):
            assert ('https://github.com/'+REPOSITORY+'/commit/'+rev).encode() in data
        if key.endswith(('.wasm','.mjs')):
            assert fetch(key+query)==data
            print(key,len(data),sha256(data).hexdigest())

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(compare,payload))
    print(len(payload),'files identical on Pages and production')
    if output:
        output.mkdir(exist_ok=False)
        for key in ['/engine.wasm','/editor.wasm']:
            (output/key[1:]).write_bytes(payload[key])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=int)
    parser.add_argument('--save',type=Path,help='New directory for the two verified Wasm files')
    args = parser.parse_args()
    verify(str(args.run),args.save)
