#!/usr/bin/env python3
"""Guard shared visual tokens and the UI guardrails that keep hosts aligned."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS_BLOOD = (ROOT / "src/tokens.blood").read_text()
TOKENS_CSS = (ROOT / "site/tokens.css").read_text()
STYLE = (ROOT / "site/style.css").read_text()
EDITOR = (ROOT / "landing/editor/palette.blood").read_text()
MAC_VIEW = (ROOT / "src/view.blood").read_text()
KIT = (ROOT / "src/kit.blood").read_text()

failures = []


def check(condition, message):
    if not condition:
        failures.append(message)


def blood_const(name):
    match = re.search(rf"pub const {name}: u32 = 0x([0-9a-fA-F]{{6}})", TOKENS_BLOOD)
    return "#" + match.group(1).lower() if match else None


def css_var(name):
    match = re.search(rf"--{name}:\s*(#[0-9a-fA-F]{{6}})", TOKENS_CSS)
    return match.group(1).lower() if match else None


shared = {
    "INK": "ink",
    "MUTED": "soft",
    "PANEL": "panel",
    "WELL": "sky",
    "EDGE": "line",
    "CORAL": "coral",
    "CORAL_HOVER": "coral-hover",
    "CORAL_PRESS": "coral-press",
    "HOVER": "hover",
    "PRESSED": "pressed",
    "CARD": "card",
    "WARNING": "warning",
    "DANGER": "danger",
    "SUCCESS": "success",
    "DISABLED": "disabled",
    "TRACK": "track",
    "TRACK_FILL": "track-fill",
}
for blood_name, css_name in shared.items():
    blood = blood_const(blood_name)
    css = css_var(css_name)
    check(blood is not None, f"missing src/tokens.blood constant {blood_name}")
    check(css is not None, f"missing site/tokens.css variable --{css_name}")
    if blood and css:
        check(blood == css, f"token drift {blood_name} {blood} != --{css_name} {css}")

# Accent restraint and independent focus feedback.
check("outline:2px solid #fff" in STYLE, "focus ring must be independent of the accent")
check("outline:2px solid var(--coral)" not in STYLE, "focus ring still uses the accent")
check("button[aria-pressed=true]{color:#ffa392;background:#442c30}" not in STYLE,
      "selected controls must not use a coral tint")
check("box-shadow:inset 0 -2px var(--coral)" in STYLE,
      "selected segments need a non-color shape cue")

# Mobile and coarse pointers keep 44 px targets.
check("@media (pointer:coarse)" in STYLE, "missing coarse pointer target rules")
check("min-height:var(--touch)" in STYLE, "touch targets must use the 44 px token")
check("prefers-reduced-motion:reduce" in STYLE, "missing reduced motion rule")

# Shared discoverability and feedback states exist in both hosts.
for marker in ["No actions match", "No shortcuts match", "No actions"]:
    check(marker in EDITOR or marker in MAC_VIEW, f"missing empty state: {marker}")
check("palette" in MAC_VIEW and "draw_palette" in MAC_VIEW, "missing Mac command palette")
check("command palette" in KIT.lower() or "Shared native controls" in KIT, "missing shared Mac kit")
check("TITLEBAR_HEIGHT" in TOKENS_BLOOD and "COMMAND_ROW_H" in TOKENS_BLOOD,
      "Mac titlebar and command row must stay separate tokens")

# Keep the stylesheet on tokens instead of accumulating raw colors.
hexes = set(re.findall(r"#[0-9a-fA-F]{3,8}\b", STYLE))
check(len(hexes) <= 32, f"style.css has {len(hexes)} raw hex colors; move them to tokens.css")
check(len(re.findall(r"var\(--", STYLE)) >= 100, "style.css should consume shared tokens")

if failures:
    for failure in failures:
        print("FAIL:", failure)
    sys.exit(1)
print("Shared UI tokens and guardrails passed")
