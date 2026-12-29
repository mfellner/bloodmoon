# Prepare a Mac for stable distribution

Source previews work with the local signature from `make install`. For stable releases keep the signing keys on the release Mac. Never paste passwords, private keys or recovery codes into chat, Git, shell arguments or build logs.

## One-time setup for the account holder

1. Check that the Apple Developer Program membership is active. In Xcode → Settings → Accounts, sign in with the team account. Select the team, open Manage Certificates and create a **Developer ID Application** certificate if needed. Follow [Apple’s certificate instructions](https://developer.apple.com/help/account/certificates/create-developer-id-certificates/) for role requirements and manual requests. An installer certificate is a different identity.
2. In Keychain Access → My Certificates, expand the certificate and verify its private key is present. Run `security find-identity -v -p codesigning` locally. Keep the output private. If an identity already exists elsewhere, use a secure transfer with the certificate owner. Avoid revoking working certificates.
3. Install full Xcode and confirm `xcrun notarytool --version` and `xcrun stapler --help` work. Create an [app-specific password](https://support.apple.com/en-us/102654) for notarization. Run the following in a private Terminal. Enter the Apple Account, team ID and app-specific password only at the interactive prompts.

```sh
xcrun notarytool store-credentials BloodMoonNotary
xcrun notarytool history --keychain-profile BloodMoonNotary
```

Tell the release owner only that the identity is available and the profile name. The history check should authenticate even when there are no submissions. See [Apple’s notarization workflow](https://developer.apple.com/documentation/security/customizing-the-notarization-workflow).

## Verification still needed before 1.0

- Use phone emulation for development. Keep physical iPhone and Android checks pending until devices are available. Record device and OS versions, portrait and landscape, touch and screen reader behavior. Open a public FITS set, pin, match, undo, cancel and retry. Download and reopen the same master. Compare samples with the CLI.
- With a physical trackpad, check **Develop** at 760 × 590 and the default size. Center the pointer over a star near a corner, spread fingers slowly, translate and release. Record the star’s position, the preview returning to full detail and any delay. Then zoom back out, interrupt with Fit and repeat with a small image at 100%. Verify that a pinch over a control leaves the photo unchanged. Record trackpad and macOS versions.
- In Finder, drag disposable public images into both Mac window sizes. Check the copy cursor, cancel with Escape, then release one file, multiple files and a folder. Repeat on an edited and zoomed photo. Check the current row, exclusions, reference, zoom and previous master. Compare the keyboard route with ⌘O. Report permission prompts and errors separately from the hidden-window tests.
- Schedule an uninterrupted VoiceOver session on the Mac. Start with Command-F5, navigate the compact and default windows by keyboard, listen for role, selection, pinned reference, progress and errors, and restore the previous VoiceOver state. An accessibility tree inspection alone cannot establish spoken feedback.
- Test a clean install on the available Apple silicon Mac as described below. Keep the existing account, preferences, work in progress and installed copy intact.

## Storage and interruption checks

BM-012 and BM-120 are still open. On the available Mac, arrange a dedicated disposable removable device, a private, expendable network share and genuinely slower storage. One device can supply the removable and slower tests if measured as such. Keep private images, backups, system directories and other people's files out of the test. Record volume type, filesystem, connection, observed throughput, build and SHA-256. Remove personal identifiers, share names and paths from the record.

The release owner should run the following separately on each mounted test volume, from a checkout on the internal disk. Set `scratch` to a **nonexistent** subdirectory of the volume. Set `cli` to the installed candidate and `raw` to the verified [eight NGC 1365 development exposures](../tracking/lco-night.md#reproduce). Use Python 3.11 or later. This checks live interference with a checkpoint and publication while preserving the original files. The process must use the chosen volume even when Python's default temp directory is elsewhere.

```sh
set -eu
: "${scratch:?set a new test directory below the mounted volume}"
: "${cli:?set the absolute path of the candidate}"
: "${raw:?set the verified public NGC 1365 directory}"
umask 077
mkdir "$scratch"
python3 -B - "$cli" "$raw" "$scratch" <<'PY'
from pathlib import Path
import sys, tempfile
sys.path.insert(0, "tests")
import live_checkpoint
where = Path(sys.argv.pop()).resolve(strict=True)
assert where.is_dir() and where.stat().st_dev != Path.cwd().stat().st_dev
tempfile.tempdir = str(where)
live_checkpoint.main()
PY
```

Repeat the [one-night and ten-night test](../tracking/many-nights.md#ten-night-retention-limit) with `python3 -B tests/interactive_memory.py "$cli" "$scratch/latency"` on the slower device. The trial builds and runs a temporary Mac test host there. Use an execution-enabled test location. Leave security settings unchanged. Compare the same inputs and settings with internal storage. Save all five paired trials per condition, including both window sizes. Require identical reopened FITS, less than 10% peak memory growth, stage p95 at most 100 ms and cancel acknowledgement at most 500 ms. Label unavailable or failed conditions.

For real power loss, arrange an isolated, expendable storage test fixture with controlled power interruption. Leave the Mac, shared systems and other mounted drives powered. Have the operator record a verified interruption during checkpoint publication and another during final output. Keep an independent clean run, input hashes and a prior complete result on unaffected storage. On recovery inspect the original files, old result, manifest, completed tiles and any staging files before retrying. Reject invalid records without publishing a partial output. Compare the resumed or safely restarted result byte for byte with the clean run. Record which path actually succeeded, plus any lost tiles or failures. A process kill, disk image, disconnect or simulated write error alone cannot verify a physical power interruption.

## Clean tests on one Mac

Use the same physical Mac for all local checks. Record the hardware once and label the environment for every result. The original plan called for a separate computer. The one-Mac setup cannot establish behavior on different hardware.

1. For account isolation, open **System Settings → Users & Groups → Add User**. Create a [standard local user](https://support.apple.com/guide/mac-help/add-a-user-or-group-mchl3e281fc9/mac) for release testing, with a private password. Skip migration and account synchronization. Switch users when convenient, keeping existing work open. Avoid copying any private images, development tools, keys or settings.
2. For a fresh operating system, use a separate clean macOS installation on this Mac. A [macOS virtual machine on Apple silicon](https://developer.apple.com/documentation/virtualization/running-macos-in-a-virtual-machine-on-apple-silicon) can isolate first launch. Label guest results as virtualized and repeat the native checks in the clean account. Use a fresh guest without shared home directories, source checkout or saved credentials. A temporary HOME under the build account only tests preference isolation.
3. Download the signed candidate ZIP with a browser. Keep quarantine and compare `shasum -a 256` with the release record. Validate the stapled ticket on the release account. Open the downloaded app normally offline with Gatekeeper enabled. Verify About and run `"Blood Moon.app/Contents/MacOS/bloodmoon" --version` from the folder containing the app. No compiler or checkout should be needed.
4. Open public test exposures, cancel, retry and save a new linear FITS. Reopen it and compare with the release reference. Record the archive digest, visible version, build, observed prompts and any failures. Repeat with the public download after publication. Keep the clean-account and guest records separate.

## Final packaging

The release owner signs the final app with hardened runtime and a secure timestamp, checks the signature, archives it with ditto, submits the ZIP with notarytool and waits for Accepted. Staple and validate the app, check Gatekeeper with `spctl --assess --type execute --verbose`, then recreate the ZIP and hash that final archive. Test that exact archive on this Mac in the clean environments above before publishing it. Rebuilding or running the ad-hoc signing target changes the candidate.
