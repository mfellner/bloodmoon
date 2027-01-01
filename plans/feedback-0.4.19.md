# Window fit feedback pass · 0.4.19

Source: the 0.4.18 build 67 screenshot and note of 1 January 2027: the editor no longer fit the browser window, with the header scrolled away and the sidebar clipped on the right.

## Catalog

1. **The editor page could scroll as a whole.** A tall or wide child could make the document taller or wider than the viewport, so the header and sidebar tabs scrolled out of view and the footer content ran past the right edge.
2. **The sidebar could not shrink inside the window.** A stored drag width was applied without a viewport limit, so a wide sidebar could leave too little room for the stage at smaller window sizes.
3. **Narrow sidebars clipped their own labels and sample buttons.** The sidebar panes needed to contain horizontal overflow and wrap preference labels and long sample names.
4. **The initial image fit could use a stale viewport size.** The resize report could arrive before the layout settled, leaving the photo sized to the stage width and clipped until the next window resize.
5. **The 320 px header overflowed by a few pixels.** The Export button and Help/sidebar controls needed compact sizes at that width, and the footer version link needed to hide.
6. Update docs, tests, version metadata and verification; commit, push and publish 0.4.19.

## Work units

1. Lock the page to the viewport with `html, body { height: 100%; overflow: hidden }`, clip `main`, `.stage` and `#viewport`, and use paint/layout containment on the viewport so the photo cannot contribute to page scroll.
2. Clamp the sidebar grid track to `clamp(280px, var(--sidebar, 360px), calc(100vw - 320px))`; keep the stage at least 320 px wide at desktop sizes.
3. Give `aside`, `.scroll` and `.sidebarExtra` `min-width: 0` and hide horizontal overflow; let `.pref` wrap and keep sample buttons within the sidebar.
4. Re-send `data-resize` sizes on the first animation frames and after `load` so the initial fit uses the settled viewport.
5. Compact the header controls and hide the footer release link below 355 px.
6. Bump version to 0.4.19 build 68; update README, web guide, compatibility, roadmap, trackers and release evidence; run Blood, Mac and web gates; publish `v0.4.19`.

## Status · 0.4.19 build 68

Implemented and verified locally. The page no longer scrolls; the header and footer stay in the window; the sidebar clamps to the available width, its panes contain horizontal overflow, and its labels and sample buttons wrap. Browser checks at 1447 × 864, 1280 × 800, 1024 × 768, 900 × 600, 800 × 600, 760 × 590, 731 × 600, 700 × 500, 600 × 800, 390 × 844, 360 × 740, 320 × 568 and 844 × 390 showed no document overflow or clipped header/footer controls. The Orion image fit is correct after load, sidebar drag to 280 px and 640 px works, and the 320 px header fits. Release evidence is recorded in [tracking/verification.md](../tracking/verification.md#published-0419-build-68).
