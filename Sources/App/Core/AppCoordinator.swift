import Cocoa

final class AppCoordinator: NSObject, NSApplicationDelegate {
    private let primaryModules: [AppModule]
    private let utilityModules: [AppModule]
    private let defaultLaunchModuleId: String
    private var statusItem: NSStatusItem?
    private var isShuttingDown = false

    private var allModules: [AppModule] {
        primaryModules + utilityModules
    }

    init(primaryModules: [AppModule], utilityModules: [AppModule], defaultLaunchModuleId: String) {
        self.primaryModules = primaryModules
        self.utilityModules = utilityModules
        self.defaultLaunchModuleId = defaultLaunchModuleId
        super.init()
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.setActivationPolicy(.regular)
        buildMainMenu()

        NSWorkspace.shared.notificationCenter.addObserver(
            forName: NSWorkspace.willPowerOffNotification,
            object: nil,
            queue: .main
        ) { [weak self] _ in
            self?.isShuttingDown = true
        }

        for module in allModules {
            module.onWindowStateChanged = { [weak self] in
                self?.syncActivationPolicy()
            }
            module.start()
        }

        buildStatusBarMenu()

        if wasLaunchedAsLoginItem() {
            syncActivationPolicy()
        } else if let initial = allModules.first(where: { $0.moduleId == defaultLaunchModuleId }) {
            initial.showWindow()
        }
    }

    private func wasLaunchedAsLoginItem() -> Bool {
        guard let event = NSAppleEventManager.shared().currentAppleEvent,
              event.eventID == kAEOpenApplication,
              let prop = event.paramDescriptor(forKeyword: keyAEPropData) else {
            return false
        }
        return prop.enumCodeValue == keyAELaunchedAsLogInItem
    }

    private func loadMenuBarIcon() -> NSImage? {
        let img = NSImage(size: NSSize(width: 18, height: 18))
        var loaded = false
        for name in ["MenuBarIcon", "MenuBarIcon@2x"] {
            if let url = Bundle.main.url(forResource: name, withExtension: "png"),
               let data = try? Data(contentsOf: url),
               let rep = NSBitmapImageRep(data: data) {
                rep.size = NSSize(width: 18, height: 18)
                img.addRepresentation(rep)
                loaded = true
            }
        }
        guard loaded else {
            let fallback = NSImage(systemSymbolName: "doc.on.doc", accessibilityDescription: "pathp")
            fallback?.isTemplate = true
            return fallback
        }
        img.isTemplate = true
        img.accessibilityDescription = "pathp"
        return img
    }

    private func buildStatusBarMenu() {
        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        if let btn = statusItem?.button {
            btn.image = loadMenuBarIcon()
            btn.image?.isTemplate = true
            btn.setAccessibilityLabel("pathp")
        }

        let menu = NSMenu()
        for module in primaryModules {
            let item = NSMenuItem(title: module.menuTitle, action: #selector(openModuleFromMenu(_:)), keyEquivalent: "")
            item.target = self
            item.representedObject = module.moduleId
            menu.addItem(item)
        }
        menu.addItem(.separator())
        for module in utilityModules {
            let item = NSMenuItem(title: module.menuTitle, action: #selector(openModuleFromMenu(_:)), keyEquivalent: "")
            item.target = self
            item.representedObject = module.moduleId
            menu.addItem(item)
        }
        let quitItem = NSMenuItem(title: "Quit both", action: #selector(quitBoth), keyEquivalent: "")
        quitItem.target = self
        menu.addItem(quitItem)

        statusItem?.menu = menu
    }

    private func buildMainMenu() {
        let mainMenu = NSMenu()

        let appMenuItem = NSMenuItem()
        mainMenu.addItem(appMenuItem)
        let appMenu = NSMenu()
        for module in primaryModules {
            let item = NSMenuItem(title: module.menuTitle, action: #selector(openModuleFromMenu(_:)), keyEquivalent: "")
            item.target = self
            item.representedObject = module.moduleId
            appMenu.addItem(item)
        }
        appMenu.addItem(.separator())
        for module in utilityModules {
            let item = NSMenuItem(title: module.menuTitle, action: #selector(openModuleFromMenu(_:)), keyEquivalent: "")
            item.target = self
            item.representedObject = module.moduleId
            appMenu.addItem(item)
        }
        let quitItem = NSMenuItem(title: "Quit both", action: #selector(quitBoth), keyEquivalent: "q")
        quitItem.target = self
        appMenu.addItem(quitItem)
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

    @objc private func openModuleFromMenu(_ sender: NSMenuItem) {
        guard let id = sender.representedObject as? String,
              let module = allModules.first(where: { $0.moduleId == id }) else {
            return
        }
        module.showWindow()
    }

    @objc private func quitBoth() {
        NSApp.terminate(nil)
    }

    private func syncActivationPolicy() {
        let anyVisible = allModules.contains { $0.isWindowVisible }
        AppActivationHelper.syncPolicy(hasVisibleWindow: anyVisible)
    }

    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        if let visible = allModules.first(where: { $0.isWindowVisible }) {
            visible.showWindow()
        } else if let fallback = allModules.first(where: { $0.moduleId == defaultLaunchModuleId }) {
            fallback.showWindow()
        }
        return true
    }

    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
        let busyModules = allModules.filter { $0.hasActiveWork }
        if !isShuttingDown && !busyModules.isEmpty {
            NSApp.setActivationPolicy(.regular)
            NSApp.activate(ignoringOtherApps: true)
            let warning = busyModules.compactMap { $0.activeWorkQuitWarning }.first
                ?? "Quitting now will cancel active work. Continue?"
            let alert = NSAlert()
            alert.alertStyle = .warning
            alert.messageText = "Operation in progress"
            alert.informativeText = warning
            alert.addButton(withTitle: "Cancel work and quit")
            alert.addButton(withTitle: "Keep running")
            alert.window.appearance = NSAppearance(named: .darkAqua)
            if alert.runModal() == .alertFirstButtonReturn {
                for module in busyModules {
                    module.cancelActiveWork()
                }
                return .terminateNow
            }
            syncActivationPolicy()
            return .terminateCancel
        }
        for module in busyModules {
            module.cancelActiveWork()
        }
        return .terminateNow
    }

    func applicationWillTerminate(_ notification: Notification) {
        for module in allModules {
            module.stopForAppTermination(isSystemShutdown: isShuttingDown)
        }
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        return false
    }
}
