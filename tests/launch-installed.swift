import AppKit
import CoreGraphics

// Start a fresh observer event loop and subscribe before requesting the launch.
// A snapshot from the openApplication callback alone can report stale flags.
let observer = NSApplication.shared
observer.setActivationPolicy(.prohibited)
guard CommandLine.arguments.count == 4 else { exit(2) }
let location = URL(fileURLWithPath: CommandLine.arguments[1]).standardizedFileURL
let home = URL(fileURLWithPath: CommandLine.arguments[2]).standardizedFileURL
let panel = CommandLine.arguments[3]
guard let bundle = Bundle(url: location), let identifier = bundle.bundleIdentifier,
      identifier == "at.mfellner.bloodmoon", ["light", "stack"].contains(panel) else { exit(2) }
let workspace = NSWorkspace.shared
let known = Set(NSRunningApplication.runningApplications(withBundleIdentifier: identifier).map(\.processIdentifier))
let config = NSWorkspace.OpenConfiguration()
config.activates = false
config.createsNewApplicationInstance = true
config.addsToRecentItems = false
config.environment = ["HOME": home.path]
config.arguments = ["gui", "--panel=" + panel]
let start = ProcessInfo.processInfo.systemUptime
var app: NSRunningApplication?
var notified = Set<pid_t>()
var monitored: NSKeyValueObservation?
var readySignal = false
var previous = ""
var exitAt: TimeInterval?
var outcome: Int32 = 1

let token = workspace.notificationCenter.addObserver(
    forName: NSWorkspace.didLaunchApplicationNotification, object: nil, queue: .main
) { note in
    if let a = note.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication,
       a.bundleIdentifier == identifier {
        notified.insert(a.processIdentifier)
    }
}
workspace.openApplication(at: location, configuration: config) { result, _ in
    guard let a = result, !known.contains(a.processIdentifier),
          a.bundleURL?.standardizedFileURL == location else {
        print("No matching new launch")
        exit(3)
    }
    app = a
    monitored = a.observe(\.isFinishedLaunching, options: [.initial, .new]) { a, _ in
        if a.isFinishedLaunching { readySignal = true }
    }
}

let timer = Timer.scheduledTimer(withTimeInterval: 0.25, repeats: true) { _ in
    let now = ProcessInfo.processInfo.systemUptime - start
    guard let app = app else {
        if now > 20 { exit(4) }
        return
    }
    let id = app.processIdentifier
    if app.isTerminated || NSRunningApplication(processIdentifier: id) == nil {
        print("New test process ended")
        exit(outcome)
    }
    if let requested = exitAt {
        if now - requested > 10 { print("Close request still pending"); exit(5) }
        return
    }
    // Never log window titles, inspect documents or address existing processes.
    let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements],
                                         kCGNullWindowID) as? [[String: Any]] ?? []
    let windows = list.filter {
        ($0[kCGWindowOwnerPID as String] as? pid_t) == id && ($0[kCGWindowLayer as String] as? Int) == 0
    }
    let finished = app.isFinishedLaunching && NSRunningApplication(processIdentifier: id)?.isFinishedLaunching == true
    let launched = notified.contains(id) && readySignal && finished && !windows.isEmpty
    let status = "windows \(windows.count), notified \(notified.contains(id)), ready \(finished), observed \(readySignal)"
    if status != previous {
        print(panel, String(format: "%.2f s", now), status)
        previous = status
    }
    guard !app.isActive else { print("Active window left intact"); exit(6) }
    if now >= 15 || (now >= 3 && launched) {
        outcome = launched ? 0 : 7
        exitAt = now
        if !app.terminate() { print("Close refused"); exit(8) }
    }
}
RunLoop.current.run()
