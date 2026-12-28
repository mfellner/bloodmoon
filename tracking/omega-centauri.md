# Omega Centauri field checks

## Inputs and credit

We used public NASA/ESA Hubble Space Telescope WFC3/IR observations from [MAST](https://archive.stsci.edu/), operated by STScI, program 11928, PI V. Kozhurina-Platais. STScI is operated by AURA for NASA. See the [WFC3 calibration report](https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/wfc3/documentation/instrument-science-reports-isrs/_documents/2013/WFC3-2013-14.pdf) and [geometric distortion calibration](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/uvis-and-ir-distortion-calibration). These are native F160W FLT products, 1014 × 1014 pixels, each about 253 seconds. The [exposure list and digests](omega-centauri.json) contain the first and third exposures of visits 01, 04 and 07 for development and 02, 05 and 09 for validation. The split was fixed from archive metadata before retrieval. Plan SHA-256 `66bed6b19214efbd05ef35a1eeb53c9a5ded383bf74ff20ac0bfd73eae008f4e`. The fields overlap. This tests unseen exposures of the same cluster.

Reference positions come from Häberle et al., [oMEGACat II](https://doi.org/10.3847/1538-4357/ad47f5), [astrometry.fits](https://doi.org/10.5281/zenodo.11104046), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The input has 1,482,835 entries. The script selects the authors’ high-quality proper-motion subset, propagates the relative motions from 2002.5 and applies a common motion estimated from 527 sources in the same sky area. This estimate uses data from the European Space Agency’s [Gaia mission](https://www.esa.int/Science_Exploration/Space_Science/Gaia), processed by the Gaia Data Processing and Analysis Consortium. National institutions, especially those in the Gaia Multilateral Agreement, fund DPAC. The query and the two medians in milliarcseconds per year appear in the [script](../tests/omega.py). See the [Gaia DR3 source model](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html). The direct bright Gaia sample was unsuitable for this detector. Only 3–10 sources per development frame had unflagged 5 × 5 neighborhoods.

## Frozen plate test

Run the following on Apple silicon with Python 3, Astropy, NumPy, SciPy and curl. Set `CLI` to the executable, `DATA` to a public-data cache and `RESULTS` to a new work directory. The explicit fetch flag downloads the catalog and six source files per split. Later archive reprocessing can change bytes. Stop if a digest differs. The repository contains no images or source catalogs.

```sh
python3 tests/omega.py "$CLI" "$DATA" "$RESULTS" --split development --fetch
python3 tests/omega.py "$CLI" "$DATA" "$RESULTS" --split validation --fetch
```

Extract SCI into single-image FITS, unchanged in electrons per second. Check all samples and the WCS at 169 points. For the independent measurements, reject any peak with DQ flags in the central 5 × 5 pixels. Use 7 × 7 local maxima above 500 electrons per second, an outer background estimate and ten Gaussian-weighted centroid iterations. Use the archive WCS only to associate catalog entries within one pixel with the next candidate beyond 1.2 pixels. This favors unambiguous sources. Catalog positions and reference plate calibrations can share systematic errors. This test measures a field fit with known correspondences. It cannot establish blind identification or absolute astrometric accuracy.

Select 64 positions near the centers of an 8 × 8 grid without sorting by fit error. The two fits train on the same 48. Reserve every fourth position for model selection. Require at least 15% and 0.001 pixel improvement and no miss above two pixels on the supplied stars. Compare the resulting FITS with Astropy on at least 500 **other** measured stars per exposure. Require at least 40 in each outer corner and the center. A corner is the outer quarter of the width and the outer quarter of the height. The center is the middle half on both axes. Require RMS below linear and at most 0.5 pixel with no increase in the 95th percentile in any corner. Require all output pixels unchanged. The reported intervals use 1,000 resamples of the occupied grid cells conditional on the fitted plate. They omit systematic catalog and association errors.

CLI 0.4.28 rejected all six development CSVs at 12 decimal places. For example, `ibcj01ttq` needs 4,347 bytes. Rounding to nine places made all six operations work in a diagnostic run. The test retains all twelve places. The candidate accepts the 64-star recipe and its bypass marker in edit history. Other operations retain their original bounds. The source CSV limit remains 32 KiB.

## Field results

The same local development CLI for 0.4.29 and the same numerical script ran on both splits, SHA-256 `8351b0b27929ad6853ae586226902e662334082a83e74c602d54b1e0a2205700` and `0a699dd4b41f6ab0403cc039e91c74042e3b6fb557d8b48a1c1fe9320b607144` respectively. Each pair below gives linear then quadratic error in pixels. The 16 checks are separate from the additional stars. The last column compares the largest of the four corner percentiles under each model. Each individual corner improved in every exposure.

| Exposure | Split | Additional stars | Check RMS | Additional RMS | 95% interval | Worst corner p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| ibcj01ttq | development | 2011 | 3.7635 → 0.2610 | 3.0655 → 0.1917 | 0.1830–0.2003 | 8.2642 → 0.3988 |
| ibcj01u9q | development | 1821 | 3.8208 → 0.2380 | 3.0816 → 0.1908 | 0.1810–0.2013 | 8.6913 → 0.4108 |
| ibcj04jdq | development | 1964 | 3.8813 → 0.1449 | 3.1618 → 0.1933 | 0.1831–0.2024 | 8.8206 → 0.3907 |
| ibcj04jtq | development | 1924 | 3.9173 → 0.2168 | 3.1439 → 0.2023 | 0.1928–0.2110 | 8.8642 → 0.3968 |
| ibcj07e0q | development | 2006 | 3.9320 → 0.2585 | 3.0956 → 0.1963 | 0.1859–0.2064 | 8.9187 → 0.4456 |
| ibcj07elq | development | 1914 | 3.7939 → 0.2224 | 3.1162 → 0.2158 | 0.2021–0.2295 | 8.6189 → 0.5117 |
| ibcj02dhq | validation | 1930 | 3.9101 → 0.2002 | 3.0962 → 0.1927 | 0.1836–0.2022 | 8.6207 → 0.4659 |
| ibcj02dxq | validation | 1952 | 4.0016 → 0.1834 | 3.1919 → 0.1897 | 0.1790–0.1987 | 8.8007 → 0.5307 |
| ibcj05pfq | validation | 1935 | 3.8387 → 0.1775 | 3.2225 → 0.1996 | 0.1874–0.2124 | 8.9143 → 0.4103 |
| ibcj05pvq | validation | 1984 | 3.7072 → 0.2547 | 3.1045 → 0.1911 | 0.1807–0.2009 | 8.6622 → 0.3454 |
| ibcj09k8q | validation | 1805 | 3.7859 → 0.1252 | 3.0695 → 0.1970 | 0.1872–0.2076 | 8.2187 → 0.4404 |
| ibcj09koq | validation | 1983 | 3.5834 → 0.1755 | 3.0879 → 0.1850 | 0.1767–0.1942 | 8.3287 → 0.3865 |

All FITS data were identical to the native science arrays. No original changed. On the first development exposure, desktop Chrome and phone-sized WebKit accepted the 4,347-byte CSV, refused a nine-pixel change to a check star, kept the successful solution, and passed Undo and Redo. Export matched CLI bytes before and after restoring the full edit history in a fresh page. Run `node tests/omega.cjs "$RESULTS"` after the development trial, with Playwright available. Append the production origin to test a matching deployed build.

Each plate was fitted independently. The six held-out exposures share sky with the development set. Joint registration, independent absolute coordinates, matched photometry and new targets need their own tests.
