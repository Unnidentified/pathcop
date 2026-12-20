import Cocoa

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

// Isolated Theme module: manages adaptive dark/light app icon switching and
// a minimal standalone Theme window containing only the App icon control.
final class ThemeModule: NSObject, NSWindowDelegate, AppModule {
    let moduleId = "theme"
    let menuTitle = "Theme"
    var onWindowStateChanged: (() -> Void)?

    private var window: NSWindow?
    private var iconModeControl: NSSegmentedControl?
    private var appearanceObservation: NSKeyValueObservation?
    private var cachedDarkIcon: NSImage?
    private var cachedLightIcon: NSImage?
    private var dockImageView: NSImageView?

    var isWindowVisible: Bool {
        window?.isVisible == true
    }

    private var currentIconMode: AppIconMode {
        let raw = UserDefaults.standard.string(forKey: AppIconMode.defaultsKey) ?? AppIconMode.auto.rawValue
        return AppIconMode(rawValue: raw) ?? .auto
    }

    func start() {
        setupAppIconObservers()
        applyAppIcon()
    }

    func showWindow() {
        NSApp.setActivationPolicy(.regular)
        if let existing = window {
            iconModeControl?.selectedSegment = currentIconMode.segmentIndex
            existing.makeKeyAndOrderFront(nil)
            NSApp.activate(ignoringOtherApps: true)
            return
        }
        buildWindow()
    }

    func windowWillClose(_ notification: Notification) {
        window?.orderOut(nil)
        onWindowStateChanged?()
    }

    private func buildWindow() {
        let w = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 320, height: 64),
            styleMask: [.titled, .closable],
            backing: .buffered,
            defer: false
        )
        w.title = "Theme"
        w.delegate = self
        w.isReleasedWhenClosed = false
        w.center()

        let cv = w.contentView!

        let iconLbl = NSTextField(labelWithString: "App icon")
        iconLbl.font = .systemFont(ofSize: 12)
        iconLbl.frame = NSRect(x: 20, y: 23, width: 66, height: 18)
        cv.addSubview(iconLbl)

        let iconSeg = NSSegmentedControl(
            labels: ["Auto", "Dark", "Light"],
            trackingMode: .selectOne,
            target: self,
            action: #selector(iconModeChanged(_:))
        )
        iconSeg.controlSize = .small
        iconSeg.frame = NSRect(x: 92, y: 20, width: 208, height: 24)
        iconSeg.selectedSegment = currentIconMode.segmentIndex
        cv.addSubview(iconSeg)
        self.iconModeControl = iconSeg

        self.window = w
        w.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    private func setupAppIconObservers() {
        appearanceObservation = NSApp.observe(\.effectiveAppearance, options: [.new]) { [weak self] _, _ in
            DispatchQueue.main.async {
                self?.applyAppIcon()
            }
        }
        let distCenter = DistributedNotificationCenter.default()
        distCenter.addObserver(
            self,
            selector: #selector(systemThemeChanged),
            name: Notification.Name("AppleInterfaceThemeChangedNotification"),
            object: nil
        )
        distCenter.addObserver(
            self,
            selector: #selector(systemThemeChanged),
            name: Notification.Name("AppleIconAppearanceThemeChangedNotification"),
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
            if let iconTheme = global["AppleIconAppearanceTheme"] as? String,
               iconTheme.localizedCaseInsensitiveContains("Dark") {
                return true
            }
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
        guard let img = loadBundledIcon(dark: useDark) else { return }
        NSApp.applicationIconImage = img

        // Render directly into NSDockTile.contentView so macOS Dock force-dark-icons
        // does not re-shade our slate #3D5462 dark icon (or override an explicit Light
        // selection) into a near-black background.
        let tile = NSApp.dockTile
        let view: NSImageView
        if let existing = dockImageView {
            view = existing
        } else {
            let iv = NSImageView(frame: NSRect(origin: .zero, size: tile.size))
            iv.imageScaling = .scaleProportionallyUpOrDown
            dockImageView = iv
            view = iv
        }
        view.frame = NSRect(origin: .zero, size: tile.size)
        view.image = img
        tile.contentView = view
        tile.display()
    }

    @objc private func iconModeChanged(_ sender: NSSegmentedControl) {
        let mode = AppIconMode.fromSegment(sender.selectedSegment)
        UserDefaults.standard.set(mode.rawValue, forKey: AppIconMode.defaultsKey)
        applyAppIcon()
    }
}
