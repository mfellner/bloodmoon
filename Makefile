APP := build/BloodMoon.app
DEST := $(HOME)/Applications/Blood Moon.app
CONTENTS := $(APP)/Contents
ICONS := build/BloodMoon.iconset

.PHONY: app test install
app: $(CONTENTS)/MacOS/bloodmoon $(CONTENTS)/Resources/BloodMoon.icns assets/Info.plist assets/orion.jpg assets/Credits.rtf LICENSE
	cp assets/Info.plist $(CONTENTS)/
	cp assets/orion.jpg assets/Credits.rtf LICENSE $(CONTENTS)/Resources/
	codesign --force --sign - $(APP)
	test "$$($(CONTENTS)/MacOS/bloodmoon --version)" = "Blood Moon $$(plutil -extract CFBundleShortVersionString raw $(CONTENTS)/Info.plist)"

$(CONTENTS)/MacOS/bloodmoon: src/*.blood package.blood package.lock
	mkdir -p $(CONTENTS)/MacOS
	blood build -o $@

$(CONTENTS)/Resources/BloodMoon.icns: src/icon.blood
	mkdir -p $(CONTENTS)/Resources $(ICONS)
	blood run bloodmoon.icon.main
	for s in 16 32 128 256 512; do \
		sips -z $$s $$s build/icon.png --out $(ICONS)/icon_$${s}x$${s}.png >/dev/null && \
		sips -z $$((2*s)) $$((2*s)) build/icon.png --out $(ICONS)/icon_$${s}x$${s}@2x.png >/dev/null || exit 1; \
	done
	iconutil -c icns $(ICONS) -o $@

test:
	blood test
	blood check
	blood lint
	python3 tests/tokens.py

install: app
	mkdir -p "$(HOME)/Applications" "$(HOME)/.local/bin"
	ditto $(APP) "$(DEST)"
	ln -sfn "$(DEST)/Contents/MacOS/bloodmoon" "$(HOME)/.local/bin/bloodmoon"

.PHONY: web web-test
web:
	sh web/build.sh

web-test: web
	node build/link/check.mjs
	node web/test.mjs --unlinked
	node web/test.mjs
	node web/worker-check.mjs
	node tests/blob_response.mjs
	node tests/streamed_fits.mjs build/web/engine.wasm
	node tests/streamed_fits.mjs build/site/engine.wasm
	node tests/review_strips.mjs build/web/engine.wasm
	node tests/review_strips.mjs build/site/engine.wasm
	node tests/large_editor.mjs

.PHONY: mac-test
mac-test: test app
	sh tests/mac.sh
