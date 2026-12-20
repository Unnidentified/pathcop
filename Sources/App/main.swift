import Cocoa

// Thin bootstrap wiring isolated modules through AppCoordinator.
// Traditional delegate bootstrap (no @main): without a Main nib, @main never
// wires the delegate, so applicationDidFinishLaunching would never fire.
let coordinator = AppCoordinator(
    primaryModules: [
        AdbPullWindowController(),
        PathcopModule()
    ],
    utilityModules: [
        ConfigModule()
    ],
    defaultLaunchModuleId: "pathcop"
)

let app = NSApplication.shared
app.delegate = coordinator
app.run()
