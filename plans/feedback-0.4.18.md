# Control feedback pass · 0.4.18

Source: the 0.4.17 build 66 screenshots and notes of 1 January 2027.

## Catalog

1. **Stack sample did not load from the Stack workspace.** The empty-state and footer sample buttons were swallowed by the review event handler while Stack was active, so **Open Orion stack · 4 frames** appeared to do nothing.
2. **The Orion stack frames were visually the same picture.** The four sample files were almost identical copies, so stepping through them did not show a real stack.
3. **Develop and Stack looked like different pictures.** The stack sample should derive from the same Orion image and return to Develop after stacking.
4. **Help hover was broken.** The caret and the tooltip shared the same `::after` pseudo-element on the Help button, producing a malformed oversized hover label.
5. **Undo exclusion was too close to the frame rows.** The button touched the first frame card when an exclusion could be undone.
6. **The right sidebar mixed unrelated sections in one scroll area.** History, Save & recovery, the preview-stretch preference and the sample buttons should live in their own scrollable pane below the active tool panel.
7. **The right sidebar was fixed.** It should resize by dragging its left edge and collapse or reopen from the header in both Develop and Stack.
8. **The user guide link was buried in the inspector.** Move it to the editor footer.
9. Update docs, tests, version metadata and verification; commit, push and publish 0.4.18.

## Work units

1. Move sample actions ahead of the review click fallback so they work in both workspaces; cover Stack workspace clicks in the web test.
2. Replace the four stack JPEGs with separate exposures of the Orion image: consistent scale, different framing offsets, exposure brightness, contrast and sensor noise; verify alignment and integration in the browser.
3. Keep the Develop sample as the same base Orion image and confirm the integrated stack returns to Develop with the stacked result.
4. Use a separate pseudo-element for the Help caret so the existing tooltip rule works; verify the hover label in Chrome.
5. Add 12 px separation below Undo exclusion; verify the gap to the first frame row.
6. Split the inspector into `#scroll` and `#sidebarExtra`; move History, Save & recovery, Preview stretch and sample buttons into the second scrollable pane.
7. Add sidebar handles in both sidebars, width state in the editor, a header collapse toggle, and mobile rules that hide the handle and let the stage fill a collapsed layout.
8. Remove the inspector footlink and add **User guide** to the status footer.
9. Bump version to 0.4.18 build 67; update README, web guide, compatibility, roadmap, trackers and release evidence; run Blood, Mac and web gates; publish `v0.4.18`.

## Status · 0.4.18 build 67

All nine work units are implemented. The sample stack now opens from the empty Stack state and the footer; its four frames are distinct Orion exposures with slight framing offsets, different exposure brightness and noise, and stack successfully to the Develop result. The Help caret uses `::before` and the hover tooltip is readable. Undo exclusion has 12 px clearance. The inspector has a separate scrollable `#sidebarExtra` pane, both sidebars have drag handles and the header toggle collapses them. The User guide link is in the footer. Local Blood, web and browser checks passed; release evidence is recorded in [tracking/verification.md](../tracking/verification.md#published-0418-build-67).
