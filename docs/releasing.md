# Release a Blood Moon checkpoint

During active development, integrate related changes locally. Run focused regressions as each change lands, then the full local suites on the integrated revision. Continue immediately when local checks pass. Group remote checks at release checkpoints with a complete observing workflow or a substantial reliability improvement. Keep unpublished local builds distinct from verified releases. Preserve prior evidence and record any skipped checks. Track unfinished scientific and usability work against the [acceptance criteria](../tracking/release-plan.md) independently of the release number. See the [current queue](../tracking/stable-1.0.md) and [GitHub releases](https://github.com/mfellner/bloodmoon/releases).

## Prepare the candidate

1. Check the working tree, remote branch, tags, installed app and last release. Use the next unused semantic version and increase the Mac build number. Keep the three-component version in `src/main.blood` (VERSION and help banner) and `assets/Info.plist` (CFBundleShortVersionString) identical. Increase CFBundleVersion as an integer.
2. Update the README release link, tagged archive URL, extracted folder name and installation instructions. Update user guides, the generated guide source, tracker and evidence for the affected workflows. Keep historical measurements tied to their original builds.
3. Run `blood pkg fetch`, `make mac-test web-test` and the [relevant comparisons](../tracking/corpus-v1.md). Check overwrite protection, failure recovery and end-to-end workflows with disposable originals. Verify the default and compact Mac windows, keyboard navigation, desktop and phone layouts. Record what ran on hardware and what ran in emulation.
4. Review the diff, run `git diff --check` and commit the reviewed files as mfellner. Exclude credentials, local images, diagnostics and generated outputs. Rebuild from the clean commit so the site links to the correct revision.

## Deliver the same commit

- Push to `main`. Track the [Pages](../.github/workflows/pages.yml) and [Apple silicon](../.github/workflows/mac.yml) runs for that exact SHA. A queued job is pending. Investigate failures before promoting a release.
- Preserve unsaved work and the previous bundle. Install the tested app in `~/Applications/Blood Moon.app` and verify the link at `~/.local/bin/bloodmoon`. Use `make install` with the app closed. When preserving an open window, stage and atomically swap the verified bundle on the same volume. Running processes keep their old version until relaunched.
- Check `bloodmoon --version`, `bloodmoon --help`, About, both bundle version keys and `codesign --verify --deep --strict`. Launch from outside the checkout. Open, edit, export and reopen a FITS file. A local ad-hoc signature is suitable for testing. Distribute source previews until Developer ID signing and notarization are verified.
- From a logged-in Mac desktop, run `sh tests/launch-installed.sh` from the repository. It checks the signature, version, application identifier and CLI link, changes to a temporary directory, then requests new background Develop and Stack instances with temporary homes. It checks a real window, launch notification, readiness and normal exit. Existing processes are excluded. If a test window becomes active the probe leaves it open. Inspect the window and preserve any work before closing it. Still check About, native commands and VoiceOver manually.
- Verify HTTPS on [home](https://bloodmoonastro.com/), [editor](https://bloodmoonastro.com/app/) and [guide](https://bloodmoonastro.com/docs/). Each version link must display the first eight SHA characters and point to the full commit on GitHub. Test a fresh browser session, a local image, a failed operation, undo, a named download and a numerical comparison with the installed CLI. Check mobile layout and touch interaction.

## Publish and verify

For a preview, set `version` to the verified numeric version and write user-facing release notes outside the checkout. Include changes, installation, test evidence, pending checks and known limits. Verify the tag is unused locally and remotely. Run these commands from the tested clean commit.

```sh
set -eu
: "${version:?Set the numeric release version}"
: "${notes:?Set the release notes path}"
sha=$(git rev-parse HEAD)
tag="v$version"
test -z "$(git status --porcelain)"
test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$sha"
test "$(bloodmoon --version)" = "Blood Moon $version"
test -z "$(git ls-remote origin "refs/tags/$tag")"
git tag -a "$tag" "$sha" -m "Blood Moon $version"
git push origin "refs/tags/$tag"
gh release create "$tag" --verify-tag --prerelease --title "Blood Moon $version" --notes-file "$notes"
gh release view "$tag" --json url,tagName,isPrerelease
git ls-remote origin "refs/tags/$tag^{}"
```

Confirm the peeled tag matches the live and installed source commit. Verify the source archive unpacks and builds. Close temporary browser sessions, servers and task-owned terminal panes. Retain the last working build for recovery. Never move a published tag. Correct a broken release with a new version, restoring the last known good behavior if necessary.

### Documentation after publication

Keep the released source and the installed build tied to the immutable tag. For a subsequent documentation push, verify the new main SHA on both workflows, compare the live site with its Pages artifact, and check the new commit link on all three routes. Confirm the previous tag still peels to the published source. Record the deployment separately. The [build identity guide](web.md#build-identity) explains how readers can tell the two revisions apart.

## Stable 1.0.0

Follow [stable setup](stable-setup.md) for certificate, notarization and test devices. Require complete [release evidence](../tracking/release-plan.md), a green build on both platforms, validated accessibility and physical phones, signed and notarized Mac distribution tested in the clean environments on the available Mac, and a public compatibility matrix. Publish the verified binary and checksum with the stable GitHub Release. Omit the preview flag only after these checks pass.

## Compare the deployment with Pages

The Linux and macOS toolchains can emit different Wasm binaries from the same commit. Check the deployment against the Pages artifact while that artifact is available. Use a clean release worktree after `make web-test` with GitHub CLI access, curl and Python 3.10 or later. Set `PAGES_RUN` to the successful Publish Blood Moon run ID. Use a fresh `build/published` directory for each comparison.

```sh
python3 tests/pages.py "$PAGES_RUN" --save build/published
node web/test.mjs --published
```

The first command verifies the run SHA, archive digest and every public file, including the versioned module URLs used by the browser. The second runs the same engine and editor tests with the downloaded Wasm modules. Keep the browser checks, including Safari, separate.
