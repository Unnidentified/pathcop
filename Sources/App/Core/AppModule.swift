import Cocoa

protocol AppModule: AnyObject {
    var moduleId: String { get }
    var menuTitle: String { get }
    var isWindowVisible: Bool { get }
    var hasActiveWork: Bool { get }
    var activeWorkQuitWarning: String? { get }
    var onWindowStateChanged: (() -> Void)? { get set }

    func start()
    func showWindow()
    func cancelActiveWork()
    func stopForAppTermination(isSystemShutdown: Bool)
}

extension AppModule {
    var hasActiveWork: Bool { false }
    var activeWorkQuitWarning: String? { nil }
    func cancelActiveWork() {}
    func stopForAppTermination(isSystemShutdown: Bool) {}
}

enum AppActivationHelper {
    static func syncPolicy(hasVisibleWindow: Bool) {
        if !hasVisibleWindow {
            NSApp.setActivationPolicy(.accessory)
        }
    }
}
