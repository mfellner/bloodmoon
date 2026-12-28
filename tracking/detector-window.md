# Match the detector window before calibration

A dark cropped two columns to the right of the lights used to be accepted. In a 96 × 64 crop of two NGC 1365 lights, 5,737 of 6,144 samples changed. The maximum absolute error against the correctly positioned dark was 10,034 ADU and the mean absolute error was 18.957 ADU. The Bayer cell also repeats after two columns, so checking only the color phase cannot detect the error.

## What to do

Apply the same trim, crop and orientation to each raw light, bias, dark and flat. To resolve a mismatch, reopen the originals and repeat the same edits. Check the detector origin and binning in the camera setup. A night or target match alone cannot establish that two windows contain the same pixels.

## Representation

Blood checks the stored width, height, planes, resolved Bayer pattern, binning, original image size and mapping of pixels to the original. It compares available `XORGSUBF` and `YORGSUBF` together and checks `CCDSEC` and `DETSEC` independently. The string `UNKNOWN` supplies no section. Duplicate fields, partial origins, invalid sections, contradictory binning and invalid maps prevent calibration. Matching metadata cannot establish physical identity if the camera omitted the window position in both files.

On an edited FITS, `BMGRID` contains `width,height,x,y,u,v`. Width and height describe the original array. Its zero-based sample `(x,y)` is the first pixel in the edited image. Each signed step is 1 for the original horizontal axis or 2 for the vertical axis. The first step follows edited columns, the second follows rows. For example, `3056,2048,111,1838,-2,1` starts at (111, 1838), steps up the original array for every output column and steps right for every row. The axes must be orthogonal and all four corners must be inside the original. `BMSUBX`, `BMSUBY`, `BMCCDSEC` and `BMDETSEC` describe the acquisition window before edits. The unedited keywords would be misleading on the cropped image.

This check runs before master construction and checkpoint creation in memory, on disk and in WebAssembly. A stack containing only lights can still register independent crops. A FITS saved by an older version or another program may lack all window history. Keep the originals. A separately integrated master must retain a common window for reuse.

## Reproduce

Use the [NGC 1365 data](lco-night.md), Astropy and NumPy. Give the CLI path and the directory containing the public originals to `python3 tests/detector.py`. It checks hashes for 100499186, 100499942 and 100494154 before and after the trial. A direct 96 × 64 crop at (200, 300) and a crop inside a larger saved crop must calibrate to byte-identical FITS. Require zero sample differences from the independent calculation. Moving the dark to (202, 300), mirroring it or turning it by 180° must fail with and without Night matching, leaving no result or checkpoint.

The development run passed all six refusals and all 6,144 signed output samples matched. The turn and crop of the [M51 sample](bayer.md) matched NumPy at all 4,462,400 pixels per output. The browser test checked full FITS bytes against those CLI exports, including after Undo and reopen. The shared tests cover transposition of a square array, all inverse turns, repeated edits, partial origins, malformed values, invalid masters and a disk checkpoint. The WebAssembly trial uses a Bayer file with the same phase in two windows displaced by two columns.

A missing location, a nonstandard detector section, different original array sizes and third-party edits that drop these cards still need operator review. Cross-camera calibration and resampling darks or flats onto a new grid are outside this representation.

## Reuse a saved dark

Take the median of two or more matching darks with **No alignment**, then save the raw FITS master. Check binning and sensor position before assigning the saved dark in another stack. Use shared masters and assign the role explicitly. An aggregate has no single acquisition time. Strict Date and Night modes still require the timed originals. Separately combined flats need the correct bias treatment. Do not subtract the same bias twice.

```sh
bloodmoon stack median dark.fit dark1.fit dark2.fit
bloodmoon calibrate LLD mean result.fit light1.fit light2.fit dark.fit
```

An earlier preview dropped the window and then rejected the correct saved dark. Now the unregistered stack retains a common detector footprint. A mixture of windows gets `BMGRID='MIXED'`. A registered, drizzled, multiband or rejection output gets `BMGRID='PROCESSED'`. Both can still be viewed and exported. Using them for detector calibration fails. The tags establish the mapping of positions. They cannot detect arbitrary changes to sensor values in another editor.

The public test adds 100494298 to the three sources above. It compares all 6,144 saved median samples and all 6,144 corrected samples with NumPy and then compares the full files with the inline result. It rejects a displaced reuse and a mixed stack. A second test compares mean, median and sigma on synthetic Bayer data in memory and on disk. A WebAssembly test reopens both mean and median masters and checks equivalent nested edits.

Development results were exact. The previous and revised M51 raw and color exports matched at all 6,258,688 and 18,776,064 samples, respectively. Their headers regained `XBINNING` and `YBINNING`. A Holomon pair from either side of midnight also regained the subframe origin (1224, 224) and all 2,174,144 signed samples matched. These are new file digests because the headers changed. Historical byte comparisons remain attached to their own releases.
