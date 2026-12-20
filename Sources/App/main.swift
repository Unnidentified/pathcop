import Cocoa
import ServiceManagement

// Shared with the FinderSync extension through a plain JSON file.
// (No App Group cert on ad-hoc builds, so a world-readable prefs file it is.
// The extension reads this fresh on every right-click, no IPC needed.)
let prefsDir = FileManager.default.homeDirectoryForCurrentUser
    .appendingPathComponent("Library/Application Support/pathp", isDirectory: true)
let prefsURL = prefsDir.appendingPathComponent("prefs.json")

struct Prefs: Codable {
    var copyPath: Bool = true
    var copyTree: Bool = true
    var copyContents: Bool = true
    var copyFilename: Bool = true
    var filenameKeepExtension: Bool = true
}

func loadPrefs() -> Prefs {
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

func migrateLegacyUserDefaultsIfNeeded() {
    let defaults = UserDefaults.standard
    guard defaults.object(forKey: "adbpull.originPath") == nil,
          let old = defaults.persistentDomain(forName: "com.gefaass.pathcop") else {
        return
    }
    for (key, value) in old where key.hasPrefix("adbpull.") {
        defaults.set(value, forKey: key)
    }
}

func savePrefs(_ p: Prefs) {
    try? FileManager.default.createDirectory(at: prefsDir, withIntermediateDirectories: true)
    if let data = try? JSONEncoder().encode(p) {
        try? data.write(to: prefsURL, options: .atomic)
    }
}

enum AppIconMode: String, CaseIterable {
    case auto
    case dark
    case light

    static let defaultsKey = "appIconMode"

    var segmentIndex: Int {
        switch self {
        case .auto: return 0
        case .dark: return 1
        case .light: return 2
        }
    }

    static func fromSegment(_ index: Int) -> AppIconMode {
        switch index {
        case 1: return .dark
        case 2: return .light
        default: return .auto
        }
    }
}

class AppDelegate: NSObject, NSApplicationDelegate, NSWindowDelegate {
    var window: NSWindow?
    var statusItem: NSStatusItem?
    let adbpullController = AdbPullWindowController()
    private var isShuttingDown = false
    private let extID = "com.gefaass.pathp.ext"
    private var appearanceObservation: NSKeyValueObservation?
    private var cachedDarkIcon: NSImage?
    private var cachedLightIcon: NSImage?
    private var iconModeControl: NSSegmentedControl?

    private func runTool(_ path: String, _ args: [String], wait: Bool = false) {
        let task = Process()
        task.executableURL = URL(fileURLWithPath: path)
        task.arguments = args
        try? task.run()
        if wait { task.waitUntilExit() }
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.setActivationPolicy(.regular)
        buildMainMenu()
        migrateLegacyUserDefaultsIfNeeded()

        // Ensure migrated or default prefs exist at Library/Application Support/pathp/prefs.json.
        let initialPrefs = loadPrefs()
        if !FileManager.default.fileExists(atPath: prefsURL.path) {
            savePrefs(initialPrefs)
        }

        NSWorkspace.shared.notificationCenter.addObserver(
            forName: NSWorkspace.willPowerOffNotification,
            object: nil, queue: .main
        ) { [weak self] _ in
            self?.isShuttingDown = true
        }

        adbpullController.onWindowClosed = { [weak self] in
            self?.updateActivationPolicy()
        }

        setupAppIconObservers()
        applyAppIcon()

        runTool("/usr/bin/pluginkit", ["-e", "use", "-i", extID])

        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        if let btn = statusItem?.button {
            btn.image = NSImage(systemSymbolName: "doc.on.doc", accessibilityDescription: "pathp")
        }
        let menu = NSMenu()
        menu.addItem(NSMenuItem(title: "adbpull", action: #selector(showAdbPullWindow), keyEquivalent: ""))
        menu.addItem(NSMenuItem(title: "pathcop", action: #selector(showPathcopWindow), keyEquivalent: ""))
        menu.addItem(.separator())
        menu.addItem(NSMenuItem(title: "Quit both", action: #selector(quitApp), keyEquivalent: ""))
        statusItem?.menu = menu

        buildPathcopWindow()
    }

    private func buildMainMenu() {
        let mainMenu = NSMenu()

        let appMenuItem = NSMenuItem()
        mainMenu.addItem(appMenuItem)
        let appMenu = NSMenu()
        appMenu.addItem(NSMenuItem(title: "adbpull", action: #selector(showAdbPullWindow), keyEquivalent: ""))
        appMenu.addItem(NSMenuItem(title: "pathcop", action: #selector(showPathcopWindow), keyEquivalent: ""))
        appMenu.addItem(.separator())
        appMenu.addItem(NSMenuItem(title: "Quit both", action: #selector(quitApp), keyEquivalent: "q"))
        appMenuItem.submenu = appMenu

        let editMenuItem = NSMenuItem()
        mainMenu.addItem(editMenuItem)
        let editMenu = NSMenu(title: "Edit")
        editMenu.addItem(NSMenuItem(title: "Cut", action: #selector(NSText.cut(_:)), keyEquivalent: "x"))
        editMenu.addItem(NSMenuItem(title: "Copy", action: #selector(NSText.copy(_:)), keyEquivalent: "c"))
        editMenu.addItem(NSMenuItem(title: "Paste", action: #selector(NSText.paste(_:)), keyEquivalent: "v"))
        editMenu.addItem(NSMenuItem(title: "Select All", action: #selector(NSText.selectAll(_:)), keyEquivalent: "a"))
        editMenuItem.submenu = editMenu

        NSApp.mainMenu = mainMenu
    }

    private var currentIconMode: AppIconMode {
        let raw = UserDefaults.standard.string(forKey: AppIconMode.defaultsKey) ?? AppIconMode.auto.rawValue
        return AppIconMode(rawValue: raw) ?? .auto
    }

    private func setupAppIconObservers() {
        appearanceObservation = NSApp.observe(\.effectiveAppearance, options: [.new]) { [weak self] _, _ in
            DispatchQueue.main.async {
                self?.applyAppIcon()
            }
        }
        DistributedNotificationCenter.default().addObserver(
            self,
            selector: #selector(systemThemeChanged),
            name: Notification.Name("AppleInterfaceThemeChangedNotification"),
            object: nil
        )
    }

    @objc private func systemThemeChanged(_ notification: Notification) {
        DispatchQueue.main.async { [weak self] in
            self?.applyAppIcon()
        }
    }

    private func isSystemDarkMode() -> Bool {
        if let global = UserDefaults.standard.persistentDomain(forName: UserDefaults.globalDomain) {
            if let style = global["AppleInterfaceStyle"] as? String {
                return style.caseInsensitiveCompare("Dark") == .orderedSame
            }
            return false
        }
        return NSApp.effectiveAppearance.bestMatch(from: [.darkAqua, .aqua]) == .darkAqua
    }

    private func loadBundledIcon(dark: Bool) -> NSImage? {
        if dark {
            if let cached = cachedDarkIcon { return cached }
            let url = Bundle.main.url(forResource: "AppIconDark", withExtension: "icns")
                ?? Bundle.main.url(forResource: "AppIcon", withExtension: "icns")
            if let url = url, let img = NSImage(contentsOf: url) {
                cachedDarkIcon = img
                return img
            }
        } else {
            if let cached = cachedLightIcon { return cached }
            if let url = Bundle.main.url(forResource: "AppIconLight", withExtension: "icns"),
               let img = NSImage(contentsOf: url) {
                cachedLightIcon = img
                return img
            }
        }
        return nil
    }

    func applyAppIcon() {
        let useDark: Bool
        switch currentIconMode {
        case .auto:
            useDark = isSystemDarkMode()
        case .dark:
            useDark = true
        case .light:
            useDark = false
        }
        if let img = loadBundledIcon(dark: useDark) {
            NSApp.applicationIconImage = img
        }
    }

    @objc private func iconModeChanged(_ sender: NSSegmentedControl) {
        let mode = AppIconMode.fromSegment(sender.selectedSegment)
        UserDefaults.standard.set(mode.rawValue, forKey: AppIconMode.defaultsKey)
        applyAppIcon()
    }

    func buildPathcopWindow() {
        if window != nil {
            iconModeControl?.selectedSegment = currentIconMode.segmentIndex
            window?.makeKeyAndOrderFront(nil)
            NSApp.activate(ignoringOtherApps: true)
            return
        }
        let w = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 320, height: 404),
                         styleMask: [.titled, .closable, .miniaturizable],
                         backing: .buffered, defer: false)
        w.title = "pathcop"
        w.delegate = self
        w.isReleasedWhenClosed = false
        w.center()

        let prefs = loadPrefs()

        let title = NSTextField(labelWithString: "Finder menu items")
        title.font = .boldSystemFont(ofSize: 13)
        title.frame = NSRect(x: 20, y: 356, width: 280, height: 20)
        w.contentView?.addSubview(title)

        let cp = NSButton(checkboxWithTitle: "Copy Path", target: self, action: #selector(toggled(_:)))
        cp.frame = NSRect(x: 20, y: 326, width: 280, height: 20)
        cp.state = prefs.copyPath ? .on : .off
        cp.identifier = NSUserInterfaceItemIdentifier("copyPath")
        w.contentView?.addSubview(cp)

        let ct = NSButton(checkboxWithTitle: "Copy Tree", target: self, action: #selector(toggled(_:)))
        ct.frame = NSRect(x: 20, y: 304, width: 280, height: 20)
        ct.state = prefs.copyTree ? .on : .off
        ct.identifier = NSUserInterfaceItemIdentifier("copyTree")
        w.contentView?.addSubview(ct)

        let cc = NSButton(checkboxWithTitle: "Copy Contents", target: self, action: #selector(toggled(_:)))
        cc.frame = NSRect(x: 20, y: 282, width: 280, height: 20)
        cc.state = prefs.copyContents ? .on : .off
        cc.identifier = NSUserInterfaceItemIdentifier("copyContents")
        w.contentView?.addSubview(cc)

        let cf = NSButton(checkboxWithTitle: "Copy Filename", target: self, action: #selector(toggled(_:)))
        cf.frame = NSRect(x: 20, y: 260, width: 280, height: 20)
        cf.state = prefs.copyFilename ? .on : .off
        cf.identifier = NSUserInterfaceItemIdentifier("copyFilename")
        w.contentView?.addSubview(cf)

        let login = NSButton(checkboxWithTitle: "Start on login", target: self, action: #selector(toggledLogin(_:)))
        login.frame = NSRect(x: 20, y: 222, width: 280, height: 20)
        login.state = isLoginItem() ? .on : .off
        w.contentView?.addSubview(login)

        let ext = NSButton(checkboxWithTitle: "Filenames keep extension", target: self, action: #selector(toggled(_:)))
        ext.frame = NSRect(x: 40, y: 200, width: 260, height: 20)
        ext.state = prefs.filenameKeepExtension ? .on : .off
        ext.identifier = NSUserInterfaceItemIdentifier("filenameKeepExtension")
        w.contentView?.addSubview(ext)

        let iconLbl = NSTextField(labelWithString: "App icon")
        iconLbl.font = .systemFont(ofSize: 12)
        iconLbl.frame = NSRect(x: 20, y: 162, width: 66, height: 18)
        w.contentView?.addSubview(iconLbl)

        let iconSeg = NSSegmentedControl(labels: ["Auto", "Dark", "Light"], trackingMode: .selectOne, target: self, action: #selector(iconModeChanged(_:)))
        iconSeg.controlSize = .small
        iconSeg.frame = NSRect(x: 92, y: 159, width: 208, height: 24)
        iconSeg.selectedSegment = currentIconMode.segmentIndex
        w.contentView?.addSubview(iconSeg)
        self.iconModeControl = iconSeg

        let hint = NSTextField(wrappingLabelWithString: "Right-click anywhere in Finder. Enable pathp first under System Settings > General > Login Items & Extensions > Finder Extensions.")
        hint.frame = NSRect(x: 20, y: 58, width: 280, height: 86)
        hint.font = .systemFont(ofSize: 11)
        hint.textColor = .secondaryLabelColor
        w.contentView?.addSubview(hint)

        let quit = NSButton(title: "Quit both", target: self, action: #selector(quitApp))
        quit.frame = NSRect(x: 20, y: 16, width: 120, height: 28)
        quit.bezelStyle = .rounded
        w.contentView?.addSubview(quit)

        self.window = w
        w.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    func isLoginItem() -> Bool {
        if #available(macOS 13.0, *) {
            return modernLoginEnabled()
        } else {
            return legacyLoginItemEnabled()
        }
    }

    func setLoginItem(_ enabled: Bool) {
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

    @objc func toggledLogin(_ sender: NSButton) {
        setLoginItem(sender.state == .on)
        // Reflect reality in case registration failed.
        sender.state = isLoginItem() ? .on : .off
    }

    @objc func toggled(_ sender: NSButton) {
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

    @objc func showPathcopWindow() {
        NSApp.setActivationPolicy(.regular)
        buildPathcopWindow()
    }

    @objc func showAdbPullWindow() {
        adbpullController.showWindow()
    }

    @objc func quitApp() {
        NSApp.terminate(nil)
    }

    private func updateActivationPolicy() {
        let pathcopOpen = (window?.isVisible == true)
        let adbpullOpen = adbpullController.isWindowVisible
        if !pathcopOpen && !adbpullOpen {
            NSApp.setActivationPolicy(.accessory)
        }
    }

    // Close button hides only this window; the other window, active adb
    // transfers, and the menu bar item keep running untouched.
    func windowWillClose(_ notification: Notification) {
        window?.orderOut(nil)
        updateActivationPolicy()
    }

    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        if adbpullController.isWindowVisible {
            adbpullController.showWindow()
        } else {
            showPathcopWindow()
        }
        return true
    }

    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
        if !isShuttingDown && adbpullController.isTransferRunning {
            NSApp.setActivationPolicy(.regular)
            NSApp.activate(ignoringOtherApps: true)
            let alert = NSAlert()
            alert.alertStyle = .warning
            alert.messageText = "Transfer in progress"
            alert.informativeText = "Quitting now will cancel the active Android transfer and stop pathp. Source files on the phone remain untouched."
            alert.addButton(withTitle: "Cancel transfer and quit")
            alert.addButton(withTitle: "Keep running")
            alert.window.appearance = NSAppearance(named: .darkAqua)
            if alert.runModal() == .alertFirstButtonReturn {
                adbpullController.cancelActiveTransfer()
                return .terminateNow
            }
            updateActivationPolicy()
            return .terminateCancel
        }
        if adbpullController.isTransferRunning {
            adbpullController.cancelActiveTransfer()
        }
        return .terminateNow
    }

    func applicationWillTerminate(_ notification: Notification) {
        adbpullController.cancelActiveTransfer()
        // Leave the extension enabled during logout/reboot. When the user
        // explicitly quits, disable and stop the extension process so
        // the Finder context menu disappears right away.
        guard !isShuttingDown else { return }
        runTool("/usr/bin/pluginkit", ["-e", "ignore", "-i", extID], wait: true)
        runTool("/usr/bin/pkill", ["-x", "pathext"], wait: true)
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        return false
    }
}

// Traditional bootstrap (no @main): without a Main nib, @main never
// wires the delegate, so didFinishLaunching would silently never fire.
let delegate = AppDelegate()
let app = NSApplication.shared
app.delegate = delegate
app.run()
