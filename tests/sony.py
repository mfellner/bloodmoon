"""Fetch only the locked public ARW subset. Never store images in the repository."""
import argparse
import hashlib
import json
from pathlib import Path

from standards import fetch, verified_file


PLAN = Path(__file__).resolve().parents[1]/'tracking/arw-inputs.json'
DIGEST = 'b52994798cb7fa4264806c365a76715ffeb6ad29068559fe8b37452ec5a814d5'


def selected(split):
    data = PLAN.read_bytes()
    assert hashlib.sha256(data).hexdigest() == DIGEST
    return [r for r in json.loads(data) if r['split'] == split or
            (split == 'development' and r['split'] == 'unsupported')]


def obtain(root, row, download):
    path = root/f"{row['id']}.ARW"
    assert row['license'] == 'CC0-1.0'
    assert row['url'].startswith(f"https://raw.pixls.us/getfile.php/{row['id']}/nice/")
    limit = 64*1024**2

    def check(data):
        assert data[:4] == b'II*\0' and hashlib.sha256(data).hexdigest() == row['sha256']

    raw = verified_file(path, download, limit, lambda: fetch(row['url'], limit, 300), check)
    print(row['id'], row['model'], len(raw), row['sha256'], flush=True)
    return path


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('folder', type=Path)
    arg.add_argument('--split', choices=['development', 'validation'], default='development')
    arg.add_argument('--fetch', action='store_true')
    a = arg.parse_args()
    a.folder.mkdir(exist_ok=True)
    for item in selected(a.split):
        obtain(a.folder, item, a.fetch)
