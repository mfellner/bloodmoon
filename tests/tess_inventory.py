"""Exercise ordered quality exclusions offline. Does not assess sky solutions."""
from pathlib import Path
import tempfile
from unittest.mock import patch

import tess


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as root:
        path=Path(root)
        # Keep the real ordered names and selection lock. No public receipt
        # can ever be compared with the synthetic quality codes below.
        first_calls=[]
        def sample(filename,key,fetch,mirror):
            first_calls.append(filename.name)
            quality=2048 if '-s0015-1-1-' in filename.name or len(first_calls)==6 else 0
            return dict(name=filename.name,quality=quality)
        with patch.object(tess,'TRACK',path),patch.object(tess,'obtain',sample):
            try:list(tess.inventory(path,True,False))
            except RuntimeError as err:assert 'sector 15 detector 1-1' in str(err)
            else:raise AssertionError('Strict acquisition must fail on an empty detector')
            assert len(first_calls)==5
            first_calls.clear()
            unavailable=[]
            rows=list(tess.inventory(path,True,False,unavailable=unavailable))
            assert unavailable==[['15','1-1']]
            assert len(rows)==len(set(first_calls))==29
            assert len([r for r in rows if not r['quality']])==23
            assert [(r['sector'],r['detector'],r['quality']) for r in rows[5:7]]==[
                (15,'1-2',2048),(15,'1-2',0)]
        with patch.object(tess,'TRACK',path),patch.object(tess,'obtain',side_effect=OSError):
            try:list(tess.inventory(path,True,False,unavailable=[]))
            except OSError:pass
            else:raise AssertionError('I/O failure must not be a quality exclusion')
    print('Strict, complete and unreadable inventory controls passed')


if __name__=='__main__':main()
