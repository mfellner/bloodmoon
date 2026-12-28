# Blood browser host

This is reusable JavaScript written for this repository. It bridges two import-free Blood WebAssembly modules to browser APIs. It has no editor controls, image algorithms, file formats, recipes or editing policy. It is separate from the upstream blood-web runtime.

## UI contract

Load `dom.mjs` as a module. The first element with `data-module` supplies the Wasm URL. The host calls `ui_open()` once and passes its handle to `ui_event(handle, input, output)`. Both slices are UTF-8 JSON. An event is an array of strings and the response is an ordered array of commands, each an array of strings. The return value is the response byte count, limited to 1 MiB. The output is decoded before applying commands because focus and storage can dispatch nested events.

Use element IDs for delegated events. Controls provide their value, validity and optional extra values named by `data-read`. Opt in to live input with `data-live`, size changes with `data-resize`, pointer capture with `data-pointer` and wheel events with `data-wheel`. The client decides how to interpret coordinates, keyboard modifiers and form fields. Pass only trusted, escaped Blood Web output to the HTML command. Supply user text via text nodes or DOM properties.

The generic `drawImage` command takes destination and source canvas IDs, x and y offsets, width and height. It clears and sizes the destination, then draws the source there at its native resolution. The caller chooses the region and display scale.

The `reveal` command takes an element ID. It scrolls the nearest edges into view and preserves keyboard focus.

## Binary tasks

The host retains picked files under opaque keys until release. A run command supplies a task ID, Wasm URL, exported symbol, comma-separated keys, UTF-8 request, two unsigned parameters, header size and maximum body size. The document streams and compiles each versioned URL asynchronously. It caches the compiled module after a successful load and sends that module by structured clone. The worker opens a fresh instance for each task. File contents stay local. Stopping during startup aborts the pending request. A late compilation result cannot start work or complete a later task. A failed fetch, worker launch or message transfer allows a new attempt. Its function receives the file slice (each file prefixed with a little-endian u32 size), request slice, two parameters and output slice. Validate sizes and resource budgets in the caller and module.

A zero result indicates an error. The header starts with a null-terminated UTF-8 string. A positive result is the body size, or a success sentinel for header-only calls. Transfer the binary body once. During the completion event, the client can draw it as RGBA pixels, retain it as a new file or download it. Later events cannot access it. Only the newest queued request runs after an active task. Stopping terminates the worker and discards queued work.

The host expects trusted modules from the same site. The host and Wasm modules are not a sandbox for third-party code.
