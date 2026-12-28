# A complete M101 night in three filters

This work makes use of observations from the Las Cumbres Observatory global telescope network. The Gordon and Betty Moore Foundation supported the upgrade of the 0.4 m network. The [archive](https://lco.global/documentation/data/archive/) supplies the originals. See the [acknowledgments and conditions](https://lco.global/observatory/acknowledgments/) and [instrument description](https://lco.global/observatory/instruments/qhy600-delta-rho-350/). This repository records public observation metadata for scientific verification. It contains no copies of these images or signed download URLs.

## Frozen split

Teide, Tenerife, camera sq33 on 0m4-36, observing day 12 May 2026. A [frozen plan](tenerife-plan.json) lists 169 frame IDs and splits, SHA-256 `b8ceb1ff37ab156b9619091457d69ecf21ad9674a13c2ad55ac80aaf29bcf557`. Request each public metadata record from `https://archive-api.lco.global/frames/ID/`. Check the archive checksum, record SHA-256 and keep originals read-only outside Git. Verify all 169 before and after each run. Keep temporary download links private.

The acquisition runs from 18:09:16 UTC to 07:43:23 UTC the next morning. Lights run from 20:58:19 to 02:05:32. Each filter has twenty 300 s exposures. Sort each band by UTC and withhold the second, fourth and every subsequent even-numbered light. The split was made from archive records before pixel inspection. Both subsets cross midnight.

| Filter | Development before / after midnight | Validation before / after midnight | Sky flats |
| --- | ---: | ---: | ---: |
| B | 6 / 4 | 5 / 5 | 10 |
| V | 6 / 4 | 6 / 4 | 5 |
| rp | 6 / 4 | 6 / 4 | 10 |

Twenty 300 s darks and 64 bias candidates share the night. Verify readout dimensions, detector region, binning, gain and set temperature from each FITS header. Classify controls by those independent criteria before selecting any masters. Compare the trim section with the bias and flat borders. Freeze a common crop using only calibration and development data. The sq34 crop from [NGC 1365](lco-night.md) cannot be assumed here.

## Checks fixed before validation

1. Start with one light per filter. Try **Date**, **Night** and **Undo match**. Night starts at noon UTC. Require zero false inclusions or exclusions against the independent roster, including the 23:45:01 and 00:00:37 B frames. Preserve each compatible reference, exclusions, crop and stretch. With a missing UTC clock, wrong gain, wrong exposure, unsuitable dark or ambiguous readout, refuse the invalid selection and keep the previous state. Include intentionally modified copies in a separate negative trial.
2. Run the unregistered calibrated mean with median masters on development first. Cross-check every decoded sample and crop with Astropy and every output sample with independent NumPy arithmetic. Require exact integer decoding and at most one float32 rounding step on finite signed output values. Count negative samples, outliers, saturation and invalid divisors. Do not mask errors by clipping. Any additional rejection or crop must be documented before opening validation. Preserve the same detector coordinates in WCS.
3. Repeat with the withheld lights only, then with all twenty per band. Pause, cancel and retry, interrupt at different checkpoints, corrupt a temporary input and reverse the relink order. Preserve the previous result. Require identical clean and resumed FITS bytes, correct headers and successful reopen. Measure the p95 input interval against 100 ms and worst cancellation acknowledgment against 500 ms in both Mac sizes. Record the browser limit if the inputs cannot be admitted.
4. For registration, reserve independent center and edge stars. Fit on development only. On held-out data require RMS at most 0.5 pixel and below the linear fit, corner p95 no higher and no SNR loss beyond measurement uncertainty. Record flux, coverage, spatial residuals and failed fits. Compare matched Siril runs on the same host, sources, crops and masters using the [release criteria](verification.md).

## Calibration selection before pixel validation

All 30 development lights are 9600 × 6422 with 1 × 1 binning, gain 0.79 and a 5 °C set point. Ten darks and five flats in each of B and rp match that size. The other ten darks and five flats in each of B and rp are 2400 × 2400. **All five V flats are 2400 × 2400.** All sizes report the same `CCDSEC`. Do not select any of the small frames for the full readout. Leave the V flat-field result open. V is a negative test for a missing matching flat. A V result without flat correction must say so explicitly.

Two full-size flats, B 94553370 and rp 94567660, show the large signal step after the last 24 columns and 34 rows when scanning inward. For 94553370 the median of column 9576 is 17,182 ADU and column 9577 is 447. Row 6388 has 17,987 and row 6389 has 498. The outermost left column and first row have 17,385 and 18,372. Medians omit the first and last 100 samples along the other axis. The first and last columns on bias 94553011 have medians of 489 ADU. Dark 94553076 is about 491 ADU. These measurements agree with `TRIMSEC` on this camera. Freeze the one-based inclusive section `[1:9576,1:6388]`, corresponding to array slice `[:6388,:9576]`. Use the same section for all full readouts. Verify all calibration headers and master divisors before opening withheld pixels.

## Separate V acquisition

[LS Her](ls-her-plan.json) on 20 April 2026 uses the same camera. Its metadata-only plan has SHA-256 `8c1dd25ae480df5fab5a3b14c2034022bc515ae80908bb655a0a5989d4ec829d`. It lists eight 300 s V lights, ten candidate V sky flats, twenty darks and 64 bias candidates. Development and validation alternate in time, starting with development at 23:32:34 UTC. Each set has three lights before midnight and one after. Use the same acceptance tests above, determine the correct subframe from its own headers and calibration borders, then freeze it before inspecting validation pixels. Keep all results separate from M101. The named target is variable, so test repeatability on comparison stars.

### Readout fixed before opening the lights

All 102 public files passed archive verification. The [locked roster](ls-her.json) has SHA-256 `787f26b70e02984597027be80bb3684977c8bd0cc577c495d9a5514f30fceff9`. Eight V lights, ten darks and 34 biases have 2400 × 2400 samples. The other ten darks, 30 biases and **all ten V flats** are 9600 × 6422 controls. Both readouts specify `CCDSEC=[1:9600,1:6422]`, binning 1 × 1, gain 0.79 and a 5 °C set point. The smaller readouts have `DATASEC` and `TRIMSEC` of `[1:2400,1:2400]` and no designated overscan. Edge medians on bias 93790315 span 495–496 ADU and on dark 93790430 span 498–500 ADU. Keep the entire small image. Require rejection of all 50 full-size controls.

Use the median of the ten 300 s darks with the lights. A matched dark already contains the bias. Include the 34 biases in the roster and verify that this does not subtract the pedestal twice. Preserve the tolerance of one float32 rounding step and exact restart bytes. Reserve validation until development passes. No V flat is compatible with LS Her. Do not mix nights to fill the gap.

## Status

All 169 M101 files passed archive checksum verification. The [independent roster](tenerife.json) of source hashes, UTC times, roles, filters and dimensions has SHA-256 `6d268505d69cbaa3b5ecf8c079aa55988135e1bc2eccda210f558c6cbf837ab3`. There are 60 lights, 30 full biases, ten full darks, ten full flats and 59 smaller controls. See [M101 measurements and restart tests](night-selection.md). Both protocols predate inspection of validation pixels. Registration, full-night interaction and matched comparisons remain open.

## LS Her V results

The local CLI had SHA-256 `9503dbb435dcc59b69b3874a4d7c077c8777dddf0925ce9c8dd65582d800b240`. Finish development before opening the held-out set. To reproduce, use Python 3.11 or later with NumPy and Astropy. Set `RAW` to the directory of originals named `ID.fits.fz`. Add `--fetch` on the first development run to obtain missing originals from the LCO archive. Each output directory must be new.

```sh
python3 tests/roster.py "$RAW" --manifest tracking/ls-her.json
for split in development validation combined
do
  python3 tests/ls_her.py "$CLI" "$RAW" "result-$split" --split "$split" || break
done
```

Header import took 30.87 ms. One run of 16 Date and Night matches yielded 1,632 correct decisions with a p95 of 0.0131 ms. The two dates have six and two lights, 17 biases and five darks each. Night included all eight lights, 34 biases and ten darks. All 16 notices explicitly reported missing flats. Every undo restored the pin, crop, locked view and exclusions. Calibration rejected every wrong-size control without an output.

| Group | Decoded samples | Mean time | Peak bytes | Restart time | Signed negatives | Beyond 6 robust σ | ≥60,000 ADU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | 276,480,000 | 3.094 s | 68,452,352 | 0.271 s | 3,192 | 73,158 | 202 |
| Validation | 276,480,000 | 3.284 s | 78,299,136 | 0.259 s | 3,289 | 57,821 | 211 |
| Combined | 299,520,000 | 3.717 s | 79,462,400 | 0.255 s | 3,258 | 83,015 | 204 |

These are single observations on one Mac with other work running. Timings include checkpoint writes. Every decoded sample matched Astropy and the maximum inverse WCS difference was below 1.38 × 10⁻¹⁰ pixel on an 81-point grid per light. The independent result is the mean in float64 less the median dark, rounded to float32. Each 5,760,000-sample result matched exactly, reopened, remained identical with biases removed and replayed byte for byte. All 102 source digests passed before and after each run. These unregistered, dark-only detector checks do not establish sky uniformity, flat correction or variable-star photometry. A separate compatible V acquisition is still needed.

| Group | FITS SHA-256 |
| --- | --- |
| Development | `556119872d67a79d267133b3fe095427458432acc13b49c606ab5b7f5ce5fac4` |
| Validation | `b92d17b86d5564c138ee46d4c0d142766c05742e94f2496561fd0e9954f1b69e` |
| Combined | `34ce7ab0fe0e1288fa4a5e2717181f4603a5f10d662e923ff6f277af23043281` |
