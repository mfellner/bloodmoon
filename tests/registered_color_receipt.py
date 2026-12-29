"""Audit new detector sampling without equating a correction to the old byte stream."""
import argparse
from pathlib import Path

from astropy.io import fits

from m31_receipt import BASELINE, FROZEN, HERE, SIRIL, controls, matched, read, sha, write
from registered_color_native import digest

TRACK = HERE.parent/'tracking'
RECIPE = '927128f4751298e7020c2f12cc298b9b3438ae2cdd1b285e071250311e162a33'
INTERRUPTION = '9314f695a7ac5de112a18c5e742a25ad5d478e7c2c1cbedf5535cb37a593912b'


def anchor(cli,siril,case):
    baseline = read(TRACK/'m31-pairs.json')
    assert baseline['cli']==FROZEN and baseline['recipe']==BASELINE and baseline['siril_cli']==SIRIL
    assert sha(HERE/'dslr_night.py')==RECIPE and sha(HERE/'paired_recovery.py')==INTERRUPTION
    frozen = read(TRACK/'registered-color-m31.json')
    result = read(case/'verified.json')
    assert result['script']==sha(HERE/'registered_color_native.py')
    assert result['cli']==sha(cli) and sha(siril)==SIRIL
    assert result['transforms']==frozen['transforms']==sha(case/'registration.csv')
    assert result['reference']==frozen['pixels']
    assert result['output']==sha(case/'average.fit')!=baseline['blood']['sha256']
    assert result['pixels']==digest(fits.getdata(case/'average.fit'))
    assert result['samples']==63078912 and result['worst_ulp']<=1 and result['outside_limit']==0
    assert result['checks']==frozen['checks'] and len(result['checks'])==5 and all(result['checks'].values())
    assert result['measured']['stars']==120 and result['measured']['blank_count']==2937
    return baseline,result


def verify(cli,siril,case,lab):
    baseline,result = anchor(cli,siril,case)
    controls(lab/'pairs/warm/siril')
    report = matched(lab,RECIPE)
    assert report['cli']==result['cli'] and report['inventory']==baseline['inventory']
    assert report['siril']['pixels']==baseline['siril']['pixels']
    assert report['blood']['sha256']==result['output']
    report.update(baseline=sha(TRACK/'m31-pairs.json'),tested=sha(case/'verified.json'),
                  transforms=result['transforms'],recovery_recipe=INTERRUPTION)
    return report


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for key in ('cli','siril','case','lab'):
        arg.add_argument(key,type=Path)
    arg.add_argument('--report',type=Path)
    a = arg.parse_args()
    if a.report:
        result = verify(a.cli,a.siril,a.case,a.lab)
        write(a.report,result)
        print(result['blood_over_siril'])
    else:
        anchor(a.cli,a.siril,a.case)
        assert read(a.lab/'inputs.json')==read(TRACK/'m31-inputs.json')
        assert read(a.lab/'setup.json')==dict(cli=sha(a.cli),siril=SIRIL,incompatible=[])
        print('Candidate, original inventory, Siril and all-sample comparison verified')
