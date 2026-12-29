# Blood browser host

This is reusable JavaScript written for this repository. It bridges two import-free Blood WebAssembly modules to browser APIs. It has no editor controls, image algorithms, file formats, recipes or editing policy. It is separate from the upstream blood-web runtime.

## UI contract

Load `dom.mjs` as a module. The first element with `data-module` supplies the Wasm URL. The host calls `ui_open()` once and passes its handle to `ui_event(handle, input, output)`. Both slices are UTF-8 JSON. An event is an array of strings and the response is an ordered array of commands, each an array of strings. The return value is the response byte count, normally within 1 MiB. For a larger response up to 8 MiB, the caller allocates the requested space and passes an empty input once to drain the encoded response. The original event runs once. The output is decoded before applying commands because focus and storage can dispatch nested events.

Use element IDs for delegated events. Controls provide their value, validity and optional extra values named by `data-read`. Opt in to live input with `data-live`, size changes with `data-resize`, pointer capture with `data-pointer` and wheel events with `data-wheel`. The client decides how to interpret coordinates, keyboard modifiers and form fields. Pass only trusted, escaped Blood Web output to the HTML command. Supply user text via text nodes or DOM properties.

The generic `drawImage` command takes destination and source canvas IDs, x and y offsets, width and height. It clears and sizes the destination, then draws the source there at its native resolution. The caller chooses the region and display scale.

The `reveal` command takes an element ID. It scrolls the nearest edges into view and preserves keyboard focus.

## Binary tasks

The host retains picked files under opaque keys until release. A run command supplies a task ID, Wasm URL, exported symbol, comma-separated keys, UTF-8 request, two unsigned parameters, header size and maximum body size. The document streams and compiles each versioned URL asynchronously. It caches the compiled module after a successful load and sends that module by structured clone. The worker opens a fresh instance for each task. File contents stay local. Stopping during startup aborts the pending request. A late compilation result cannot start work or complete a later task. A failed fetch, worker launch or message transfer allows a new attempt. Its function receives the file slice (each file prefixed with a little-endian u32 size), request slice, two parameters and output slice. Validate sizes and resource budgets in the caller and module.

A zero result indicates an error. The header starts with a null-terminated UTF-8 string. A positive result is the body size, or a success sentinel for header-only calls. Transfer the binary body once. During the completion event, the client can draw it as RGBA pixels, retain it as a new file or download it. Later events cannot access it. Only the newest queued request runs after an active task. Stopping terminates the worker and discards queued work.

### Optional file ranges

A final unsigned argument on `run` selects a bounded exchange buffer in bytes, up to 16 MiB. A zero value keeps the single-call interface. The worker calls the named symbol with suffix `_open` once and passes its handle before the usual arguments on subsequent calls. The first input is an array of little-endian uint32 file lengths. A return value of `0xffffffff` requests a read. The header starts with a little-endian uint32 count and that many triples of file index, offset and byte length, all little-endian uint32. A null-terminated progress string may follow. A zero count requests a compute-only turn with no file reads. It must include a new nonempty progress string. Alternatively, set the count word’s high bit and use its low 31 bits as a positive cursor. Such a turn has no triples and must carry a nonempty string. The cursor must increase strictly on consecutive marked turns, even if the display text changes. A regular count resets it. Either kind of compute-only turn receives zero input bytes on its next call. The caller receives a `progress` event with the job ID and text only when the text changes.

The adapter checks every interval and the combined size before reading. The next input contains exactly the requested bytes in order, without length prefixes. Each callback uses a fresh view of memory. A short read fails the job. Cancellation drops the worker, outstanding requests and instance. The host keeps no per-file interpretation or progress rules.

The host expects trusted modules from the same site. The host and Wasm modules are not a sandbox for third-party code.

### Optional chunked response

A range job may append a maximum total response length after the input range budget. Zero keeps the existing return convention. For streamed responses, the capacity is the maximum body size per call (up to 16 MiB), and the combined length is limited to 256 MiB.

Return `0xfffffffe` with three little-endian u32 values in the header. Give the cumulative prior byte count, the nonzero length to copy from the body, and the total expected length. The host snapshots each part before making another call with an empty input. Reads and progress can alternate with writes. Return 1 with a UTF-8 header to commit only when the exact total has been received. The result is a Blob, suitable for retain or download. Invalid offsets, inconsistent lengths, more than 65,536 parts, errors and cancellation discard the result. No partial data crosses to the UI.
