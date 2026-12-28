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

- Provide a physical iPhone and Android phone for Safari and Chrome. Record device and OS versions, portrait and landscape, touch and screen reader behavior. Open a public FITS set, pin, match, undo, cancel and retry. Download and reopen the same master. Compare samples with the CLI.
- Schedule an uninterrupted VoiceOver session on the Mac. Start with Command-F5, navigate the compact and default windows by keyboard, listen for role, selection, pinned reference, progress and errors, and restore the previous VoiceOver state. An accessibility tree inspection alone cannot establish spoken feedback.
- Arrange access to a second clean Apple silicon Mac or a tester with one. Download the signed release candidate through a browser, retain quarantine and verify the SHA-256 against the release record. Validate the stapled ticket, open normally offline, check About and run the bundled CLI outside the source tree. Process, export and reopen a disposable FITS. Preserve Gatekeeper settings. Record the observed results and artifact digest. A new account or emulator on the build Mac provides partial evidence only.

The release owner signs the final app with hardened runtime and a secure timestamp, checks the signature, archives it with ditto, submits the ZIP with notarytool and waits for Accepted. Staple and validate the app, check Gatekeeper with `spctl --assess --type execute --verbose`, then recreate the ZIP and hash that final archive. Test that exact archive on the clean Mac before publishing it. Rebuilding or running the ad-hoc signing target changes the candidate.
