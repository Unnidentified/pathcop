import Cocoa
import ServiceManagement

// Isolated pathcop module: owns FinderSync extension lifecycle, prefs.json
// sharing/migration, login item, and the pathcop settings window.
final class PathcopModule: NSObject, NSWindowDelegate, AppModule {
    let moduleId = "pathcop"
    let menuTitle = "pathcop"
    var onWindowStateChanged: (() -> Void)?

    private var window: NSWindow?
    private let extID = "com.gefaass.pathp.ext"
    private var extensionStopped = false

    private let prefsDir = FileManager.default.homeDirectoryForCurrentUser
        .appendingPathComponent("Library/Application Support/pathp", isDirectory: true)
    private var prefsURL: URL {
        prefsDir.appendingPathComponent("prefs.json")
    }

    private struct Prefs: Codable {
        var copyPath: Bool = true
        var copyTree: Bool = true
        var copyContents: Bool = true
        var copyFilename: Bool = true
        var filenameKeepExtension: Bool = true
    }

    var isWindowVisible: Bool {
        window?.isVisible == true
    }

    func start() {
        let initial = loadPrefs()
        if !FileManager.default.fileExists(atPath: prefsURL.path) {
            savePrefs(initial)
        }
        enableExtension()
    }

    func showWindow() {
        NSApp.setActivationPolicy(.regular)
        if extensionStopped {
            enableExtension()
        }
        if let existing = window {
            existing.makeKeyAndOrderFront(nil)
            NSApp.activate(ignoringOtherApps: true)
            return
        }
        buildWindow()
    }

    func stopForAppTermination(isSystemShutdown: Bool) {
        // Leave the extension enabled during logout/reboot. When the user
        // explicitly quits, disable and stop the extension process so
        // the Finder context menu disappears right away.
        guard !isSystemShutdown else { return }
        disableAndStopExtension(wait: true)
    }

    func windowWillClose(_ notification: Notification) {
        window?.orderOut(nil)
        onWindowStateChanged?()
    }

    private func runTool(_ path: String, _ args: [String], wait: Bool = false) {
        let task = Process()
        task.executableURL = URL(fileURLWithPath: path)
        task.arguments = args
        try? task.run()
        if wait { task.waitUntilExit() }
    }

    private func enableExtension() {
        extensionStopped = false
        runTool("/usr/bin/pluginkit", ["-e", "use", "-i", extID])
    }

    private func disableAndStopExtension(wait: Bool) {
        extensionStopped = true
        runTool("/usr/bin/pluginkit", ["-e", "ignore", "-i", extID], wait: wait)
        runTool("/usr/bin/pkill", ["-x", "pathext"], wait: wait)
    }

    private func loadPrefs() -> Prefs {
        // Migrate from older pathcop or CopyPath locations once.
        let fm = FileManager.default
        let support = fm.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support", isDirectory: true)
        if !fm.fileExists(atPath: prefsURL.path) {
            for legacy in ["pathcop/prefs.json", "CopyPath/prefs.json"] {
                let oldURL = support.appendingPathComponent(legacy)
                if fm.fileExists(atPath: oldURL.path) {
                    try? fm.createDirectory(at: prefsDir, withIntermediateDirectories: true)
                    try? fm.copyItem(at: oldURL, to: prefsURL)
                    break
                }
            }
        }
        if let data = try? Data(contentsOf: prefsURL),
           let p = try? JSONDecoder().decode(Prefs.self, from: data) {
            return p
        }
        return Prefs()
    }

    private func savePrefs(_ p: Prefs) {
        try? FileManager.default.createDirectory(at: prefsDir, withIntermediateDirectories: true)
        if let data = try? JSONEncoder().encode(p) {
            try? data.write(to: prefsURL, options: .atomic)
        }
    }

    private func buildWindow() {
        let w = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 320, height: 360),
            styleMask: [.titled, .closable, .miniaturizable],
            backing: .buffered,
            defer: false
        )
        w.title = "pathcop"
        w.delegate = self
        w.isReleasedWhenClosed = false
        w.center()

        let prefs = loadPrefs()

        let title = NSTextField(labelWithString: "Finder menu items")
        title.font = .boldSystemFont(ofSize: 13)
        title.frame = NSRect(x: 20, y: 314, width: 280, height: 20)
        w.contentView?.addSubview(title)

        let cp = NSButton(checkboxWithTitle: "Copy Path", target: self, action: #selector(toggled(_:)))
        cp.frame = NSRect(x: 20, y: 284, width: 280, height: 20)
        cp.state = prefs.copyPath ? .on : .off
        cp.identifier = NSUserInterfaceItemIdentifier("copyPath")
        w.contentView?.addSubview(cp)

        let ct = NSButton(checkboxWithTitle: "Copy Tree", target: self, action: #selector(toggled(_:)))
        ct.frame = NSRect(x: 20, y: 262, width: 280, height: 20)
        ct.state = prefs.copyTree ? .on : .off
        ct.identifier = NSUserInterfaceItemIdentifier("copyTree")
        w.contentView?.addSubview(ct)

        let cc = NSButton(checkboxWithTitle: "Copy Contents", target: self, action: #selector(toggled(_:)))
        cc.frame = NSRect(x: 20, y: 240, width: 280, height: 20)
        cc.state = prefs.copyContents ? .on : .off
        cc.identifier = NSUserInterfaceItemIdentifier("copyContents")
        w.contentView?.addSubview(cc)

        let cf = NSButton(checkboxWithTitle: "Copy Filename", target: self, action: #selector(toggled(_:)))
        cf.frame = NSRect(x: 20, y: 218, width: 280, height: 20)
        cf.state = prefs.copyFilename ? .on : .off
        cf.identifier = NSUserInterfaceItemIdentifier("copyFilename")
        w.contentView?.addSubview(cf)

        let ext = NSButton(checkboxWithTitle: "Filenames keep extension", target: self, action: #selector(toggled(_:)))
        ext.frame = NSRect(x: 40, y: 196, width: 260, height: 20)
        ext.state = prefs.filenameKeepExtension ? .on : .off
        ext.identifier = NSUserInterfaceItemIdentifier("filenameKeepExtension")
        w.contentView?.addSubview(ext)

        let login = NSButton(checkboxWithTitle: "Start on login", target: self, action: #selector(toggledLogin(_:)))
        login.frame = NSRect(x: 20, y: 160, width: 280, height: 20)
        login.state = isLoginItem() ? .on : .off
        w.contentView?.addSubview(login)

        let hint = NSTextField(wrappingLabelWithString: "Right-click anywhere in Finder. Enable pathp first under System Settings > General > Login Items & Extensions > Finder Extensions.")
        hint.frame = NSRect(x: 20, y: 60, width: 280, height: 82)
        hint.font = .systemFont(ofSize: 11)
        hint.textColor = .secondaryLabelColor
        w.contentView?.addSubview(hint)

        let quit = NSButton(title: "Quit pathcop", target: self, action: #selector(quitPathcopOnly))
        quit.frame = NSRect(x: 20, y: 16, width: 120, height: 28)
        quit.bezelStyle = .rounded
        w.contentView?.addSubview(quit)

        self.window = w
        w.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    @objc private func quitPathcopOnly() {
        disableAndStopExtension(wait: false)
        window?.orderOut(nil)
        onWindowStateChanged?()
    }

    private func isLoginItem() -> Bool {
        if #available(macOS 13.0, *) {
            return modernLoginEnabled()
        } else {
            return legacyLoginItemEnabled()
        }
    }

    private func setLoginItem(_ enabled: Bool) {
        if #available(macOS 13.0, *) {
            modernSetLogin(enabled: enabled)
        } else {
            setLegacyLoginItem(enabled)
        }
    }

    @available(macOS 13.0, *)
    private func modernLoginEnabled() -> Bool {
        SMAppService.mainApp.status == .enabled
    }

    @available(macOS 13.0, *)
    private func modernSetLogin(enabled: Bool) {
        do {
            if enabled {
                try SMAppService.mainApp.register()
            } else {
                try SMAppService.mainApp.unregister()
            }
        } catch {
            NSSound.beep()
        }
    }

    // macOS 11/12 fallback: LSSharedFileList login items.
    private func loginItemsList() -> LSSharedFileList? {
        LSSharedFileListCreate(nil, kLSSharedFileListSessionLoginItems.takeRetainedValue(), nil)?.takeRetainedValue()
    }

    private func legacyLoginItemEnabled() -> Bool {
        guard let list = loginItemsList() else { return false }
        let items = LSSharedFileListCopySnapshot(list, nil)?.takeRetainedValue() as? [LSSharedFileListItem] ?? []
        let appURL = Bundle.main.bundleURL as URL
        for item in items {
            var resolved: Unmanaged<CFURL>?
            if LSSharedFileListItemResolve(item, 0, &resolved, nil) == noErr,
               let url = resolved?.takeRetainedValue() as URL?,
               url == appURL {
                return true
            }
        }
        return false
    }

    private func setLegacyLoginItem(_ enabled: Bool) {
        guard let list = loginItemsList() else { NSSound.beep(); return }
        let appURL = Bundle.main.bundleURL as CFURL
        if enabled {
            LSSharedFileListInsertItemURL(list, kLSSharedFileListItemBeforeFirst.takeRetainedValue(), nil, nil, appURL, nil, nil)
        } else {
            let items = LSSharedFileListCopySnapshot(list, nil)?.takeRetainedValue() as? [LSSharedFileListItem] ?? []
            let target = Bundle.main.bundleURL
            for item in items {
                var resolved: Unmanaged<CFURL>?
                if LSSharedFileListItemResolve(item, 0, &resolved, nil) == noErr,
                   let url = resolved?.takeRetainedValue() as URL?,
                   url == target {
                    LSSharedFileListItemRemove(list, item)
                }
            }
        }
    }

    @objc private func toggledLogin(_ sender: NSButton) {
        setLoginItem(sender.state == .on)
        sender.state = isLoginItem() ? .on : .off
    }

    @objc private func toggled(_ sender: NSButton) {
        var prefs = loadPrefs()
        switch sender.identifier?.rawValue {
        case "copyPath": prefs.copyPath = sender.state == .on
        case "copyTree": prefs.copyTree = sender.state == .on
        case "copyContents": prefs.copyContents = sender.state == .on
        case "copyFilename": prefs.copyFilename = sender.state == .on
        case "filenameKeepExtension": prefs.filenameKeepExtension = sender.state == .on
        default: break
        }
        savePrefs(prefs)
    }
}
