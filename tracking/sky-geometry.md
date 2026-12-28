# Sky coordinates after geometry

The public [NGC 1365](lco-night.md) development light 100499186 supplied a TAN WCS. Before this change, `bloodmoon sky` at column 2524, row 1034 reported 53.98601861387834°, −36.58524491497467°. After `trimsec=24,0,0,0` the same call at 2500,1000 failed with a malformed header. The new output reported the original pair exactly. These checks measure preservation of a supplied solution. Catalog accuracy and residuals need independent stars.

## Mapping

FITS reference pixels are one-based. Subtract the crop origin, then reverse a reflected component with `extent + 1 − coordinate`. For a quarter turn, swap the components as well. If the detector displacement transforms by a signed permutation P, the CD matrix becomes CD Pᵀ. Each SIP vector polynomial f becomes P f(Pᵀ u). Apply the same rule to the optional inverse coefficients. The [registered SIP convention](https://fits.gsfc.nasa.gov/registry/sip/) and [Astropy notes on inconsistent SIP headers](https://docs.astropy.org/en/stable/wcs/note_sip.html) describe how these cards are interpreted.

Keep a complete primary two-axis RA/Dec TAN or TAN-SIP solution with degree units, supported orders 2 through 5, and CD or PC with CDELT. Ordinary TAN also accepts CDELT and a legacy CROTA2 angle within one turn if any CROTA1 agrees. Reject mixed rotation conventions. The output uses CD. Retain the timing and observing-site cards, including MJD-OBS and OBSGEO coordinates, when present. Obsolete detector sections and alternate coordinate systems are omitted. An incomplete or unsupported celestial solution can be dropped, with a HISTORY entry if CTYPE1 was present. Check the header after any operation. Keep the source files.

## Reproduce

From the checkout use NumPy and Astropy. Obtain [M51](bayer.md), the [NGC 1365 development images](lco-night.md) and the [M101 development light](tenerife.md) from their original sources. Use the ID as the file stem for archive downloads. Omit the optional directories to run the synthetic portion alone.

```sh
make mac-test web-test
bin=build/BloodMoon.app/Contents/MacOS/bloodmoon
python3 tests/coordinates.py "$bin" --m51 "$M51" --lco "$LCO" --teide "$TEIDE"
node tests/whirlpool.cjs "$M51"
```

The local build 52 candidate used NumPy to crop and turn the arrays and Astropy with wcslib to project detector positions. Compare all samples exactly and check each sky axis to 10⁻¹⁰ degree with wrap at zero right ascension. Check the numerical inverse to 10⁻⁶ pixel. The synthetic set includes explicit CD, implicit and explicit PC, unequal scales with a 359° rotation, mixed-order SIP and an off-image reference pixel. For each of five solutions, check Crop, bottom-origin crop and Trim sensor with extra margins, each unturned, turned three ways and reflected both ways. Measure the approximate inverse SIP polynomial separately to 10⁻⁹ pixel.

| Input | Samples checked | Positions | Largest sky difference in degrees | Largest inverse difference in pixels |
| --- | ---: | ---: | ---: | ---: |
| Synthetic, 90 outputs | 321,300 | 7,290 | 5.69 × 10⁻¹⁴ | 1.85 × 10⁻¹⁰ |
| M51 Light0001, six orientations | 26,774,400 | 486 | 2.85 × 10⁻¹⁴ | 7.64 × 10⁻¹¹ |
| NGC 1365 100499186, trim | 61,018,176 | 81 | 0 | 1.46 × 10⁻¹⁰ |
| M101 94554074, header trim only | 61,171,488 | 81 | 2.85 × 10⁻¹⁴ | 1.35 × 10⁻¹⁰ |

Nonzero maxima are rounded upward. All sample comparisons were exact. The M101 header trim here tests coordinate mapping only. Use development calibration data to determine the active region before opening the withheld set. The NGC 1365 and M101 checks use observations from the Las Cumbres Observatory global telescope network. The Gordon and Betty Moore Foundation supported the upgrade of the 0.4 m network. See [LCO acknowledgments](https://lco.global/observatory/acknowledgments/).

The web check processes M51 at 1440 × 900 in Chrome and 390 × 844 in mobile WebKit emulation. Export a cropped and rotated light, undo the rotation, export the crop and reopen the first result. Both FITS files must match the corresponding CLI output, including the header. The native test checks the original master and processed export separately, plus bypass, undo, redo, failed rotation and reopen.

## Registered masters

Pin a solved reference light before registering on fixed stars. A registered FITS adopts that grid. The first light supplies the solution even if a dark comes first in the input list. The code only transfers the supported celestial cards. A master does not inherit the time or exposure of one light. Aligned images retain the `PROCESSED` detector marker. No alignment and moving targets make no claim of a common star grid. Unsupported or incomplete solutions with a first celestial axis leave a HISTORY note.

On the public [Whirlpool pair](bayer.md) the earlier CLI matched 31 stars at 0.045637 pixel RMS. Its RGB master lost both celestial axes. The new result preserved every one of the 18,776,064 RGB values. Astropy reported no angular difference at 961 points and an inverse error below 9 × 10⁻¹¹ pixel. The SHA-256 of the full FITS was `ac0b41fb75a0f9de6f1cd7daac6c9723edead0658b7f9d93590483b8fa4e2782`. Desktop Chrome and phone-sized WebKit exported byte-identical copies. A fixed grid can be transferred even if the image registration is imperfect. Use independent stars to check alignment accuracy.

For drizzle the zero-based output coordinate is `2 x + 0.5`. The FITS reference coordinate is one based, so its transformed value is `2 CRPIX − 0.5`. The CD matrix halves. A degree n SIP coefficient has units of pixel to the power 1 − n, so its factor is 2 to the power 1 − n. This includes the optional inverse coefficients. The angular fit error stays in arcseconds. The two check errors measured in pixels double.

The synthetic control first rotates or reflects a solved star field, then runs the actual drizzle reducer. Six orientations and four ordinary alignment and reduction combinations are each checked on a 31 × 31 grid with absolute error limits of 10⁻¹⁰ degrees and 10⁻⁶ pixel. A separate Blood test includes a dark before the lights, conflicting sky coordinates, complete calibrated replay, a malformed solution and the unaligned and moving controls. Run `tests/coordinates.py` and `tests/whirlpool.cjs` using the public M51 data as above.
