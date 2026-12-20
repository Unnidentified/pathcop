import Cocoa
import UniformTypeIdentifiers

private enum AdbPullPrefKey {
    static let origin = "adbpull.originPath"
    static let destination = "adbpull.destinationPath"
    static let preserveTimestamps = "adbpull.preserveTimestamps"
    static let maintainFolderStructure = "adbpull.maintainFolderStructure"
    static let skipNomedia = "adbpull.skipNomedia"
    static let verifySha256 = "adbpull.verifySha256"
}

private final class RemoteNode {
    let name: String
    let fullPath: String
    let isDirectory: Bool
    let sizeBytes: Int64
    let isPlaceholder: Bool
    var children: [RemoteNode]?
    var isLoading = false

    init(name: String, fullPath: String, isDirectory: Bool, sizeBytes: Int64, isPlaceholder: Bool = false) {
        self.name = name
        self.fullPath = fullPath
        self.isDirectory = isDirectory
        self.sizeBytes = sizeBytes
        self.isPlaceholder = isPlaceholder
    }

    static func placeholder(_ text: String) -> RemoteNode {
        return RemoteNode(name: text, fullPath: "", isDirectory: false, sizeBytes: 0, isPlaceholder: true)
    }
}

private final class BrowserPanel: NSPanel {
    var onToggleHidden: (() -> Void)?

    override func performKeyEquivalent(with event: NSEvent) -> Bool {
        let flags = event.modifierFlags.intersection(.deviceIndependentFlagsMask)
        if flags == [.command, .shift], event.charactersIgnoringModifiers == "." {
            onToggleHidden?()
            return true
        }
        return super.performKeyEquivalent(with: event)
    }
}

private final class RemoteNameCellView: NSTableCellView {
    let iconView = NSImageView()
    let nameLabel = NSTextField(labelWithString: "")

    override init(frame frameRect: NSRect) {
        super.init(frame: frameRect)

        iconView.translatesAutoresizingMaskIntoConstraints = false
        iconView.imageScaling = .scaleProportionallyDown

        nameLabel.translatesAutoresizingMaskIntoConstraints = false
        nameLabel.font = .systemFont(ofSize: 12)
        nameLabel.lineBreakMode = .byTruncatingMiddle
        nameLabel.setContentCompressionResistancePriority(.defaultLow, for: .horizontal)

        addSubview(iconView)
        addSubview(nameLabel)
        self.imageView = iconView
        self.textField = nameLabel

        NSLayoutConstraint.activate([
            iconView.leadingAnchor.constraint(equalTo: leadingAnchor, constant: 4),
            iconView.centerYAnchor.constraint(equalTo: centerYAnchor),
            iconView.widthAnchor.constraint(equalToConstant: 16),
            iconView.heightAnchor.constraint(equalToConstant: 16),

            nameLabel.leadingAnchor.constraint(equalTo: iconView.trailingAnchor, constant: 6),
            nameLabel.centerYAnchor.constraint(equalTo: centerYAnchor),
            nameLabel.trailingAnchor.constraint(equalTo: trailingAnchor, constant: -4)
        ])
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }
}

private final class RemoteSizeCellView: NSTableCellView {
    let sizeLabel = NSTextField(labelWithString: "")

    override init(frame frameRect: NSRect) {
        super.init(frame: frameRect)

        sizeLabel.translatesAutoresizingMaskIntoConstraints = false
        sizeLabel.font = .monospacedDigitSystemFont(ofSize: 11, weight: .regular)
        sizeLabel.textColor = .secondaryLabelColor
        sizeLabel.alignment = .right
        sizeLabel.lineBreakMode = .byClipping

        addSubview(sizeLabel)
        self.textField = sizeLabel

        NSLayoutConstraint.activate([
            sizeLabel.leadingAnchor.constraint(equalTo: leadingAnchor, constant: 2),
            sizeLabel.trailingAnchor.constraint(equalTo: trailingAnchor, constant: -8),
            sizeLabel.centerYAnchor.constraint(equalTo: centerYAnchor)
        ])
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    override var backgroundStyle: NSView.BackgroundStyle {
        didSet {
            sizeLabel.textColor = (backgroundStyle == .emphasized) ? .selectedControlTextColor : .secondaryLabelColor
        }
    }
}

// Finder-style list sheet for browsing folders and files on the connected Android device.
final class RemoteBrowserSheet: NSObject, NSOutlineViewDataSource, NSOutlineViewDelegate {
    let panel: NSPanel
    private let adbPath: String
    private let serial: String
    private var currentPath: String
    private var rootNodes: [RemoteNode] = []
    private var showHidden = false
    private var loadGeneration = 0
    private var iconCache: [String: NSImage] = [:]

    private let pathLabel: NSTextField
    private let statusLabel: NSTextField
    private let outlineView: NSOutlineView
    private let upButton: NSButton
    private let refreshButton: NSButton
    private let selectButton: NSButton
    private let onSelect: (String) -> Void
    private var deviceUnavailable = false

    init(adbPath: String, serial: String, initialPath: String, onSelect: @escaping (String) -> Void) {
        self.adbPath = adbPath
        self.serial = serial
        self.currentPath = initialPath.isEmpty ? "/storage/emulated/0" : initialPath
        self.onSelect = onSelect

        let p = BrowserPanel(
            contentRect: NSRect(x: 0, y: 0, width: 390, height: 380),
            styleMask: [.titled, .closable, .resizable],
            backing: .buffered,
            defer: false
        )
        p.title = "Select Android folder or file"
        p.appearance = NSAppearance(named: .darkAqua)
        p.minSize = NSSize(width: 340, height: 300)
        self.panel = p

        let content = p.contentView!

        let up = NSButton(title: "Up", target: nil, action: nil)
        up.translatesAutoresizingMaskIntoConstraints = false
        up.bezelStyle = .rounded
        up.controlSize = .small
        content.addSubview(up)
        self.upButton = up

        let pathLbl = NSTextField(labelWithString: self.currentPath)
        pathLbl.translatesAutoresizingMaskIntoConstraints = false
        pathLbl.font = .systemFont(ofSize: 11)
        pathLbl.textColor = .secondaryLabelColor
        pathLbl.lineBreakMode = .byTruncatingHead
        pathLbl.setContentCompressionResistancePriority(.defaultLow, for: .horizontal)
        content.addSubview(pathLbl)
        self.pathLabel = pathLbl

        let refresh = NSButton(title: "Refresh", target: nil, action: nil)
        refresh.translatesAutoresizingMaskIntoConstraints = false
        refresh.bezelStyle = .rounded
        refresh.controlSize = .small
        content.addSubview(refresh)
        self.refreshButton = refresh

        let scroll = NSScrollView()
        scroll.translatesAutoresizingMaskIntoConstraints = false
        scroll.hasVerticalScroller = true
        scroll.borderType = .bezelBorder
        scroll.autohidesScrollers = true
        scroll.drawsBackground = true
        scroll.backgroundColor = .controlBackgroundColor

        let ov = NSOutlineView()
        let nameCol = NSTableColumn(identifier: NSUserInterfaceItemIdentifier("name"))
        nameCol.width = 250
        nameCol.minWidth = 140
        nameCol.resizingMask = .autoresizingMask
        ov.addTableColumn(nameCol)

        let sizeCol = NSTableColumn(identifier: NSUserInterfaceItemIdentifier("size"))
        sizeCol.width = 76
        sizeCol.minWidth = 76
        sizeCol.maxWidth = 76
        sizeCol.resizingMask = []
        ov.addTableColumn(sizeCol)

        ov.outlineTableColumn = nameCol
        ov.headerView = nil
        ov.style = .plain
        ov.rowHeight = 24
        ov.intercellSpacing = NSSize(width: 4, height: 0)
        ov.indentationPerLevel = 16
        ov.indentationMarkerFollowsCell = true
        ov.usesAlternatingRowBackgroundColors = true
        ov.columnAutoresizingStyle = .firstColumnOnlyAutoresizingStyle
        scroll.documentView = ov
        content.addSubview(scroll)
        self.outlineView = ov

        let st = NSTextField(labelWithString: "Expand folders with triangles, double-click to open.")
        st.translatesAutoresizingMaskIntoConstraints = false
        st.font = .systemFont(ofSize: 11)
        st.textColor = .secondaryLabelColor
        st.lineBreakMode = .byTruncatingTail
        content.addSubview(st)
        self.statusLabel = st

        let cancelBtn = NSButton(title: "Cancel", target: nil, action: nil)
        cancelBtn.translatesAutoresizingMaskIntoConstraints = false
        cancelBtn.bezelStyle = .rounded
        cancelBtn.keyEquivalent = "\u{1b}"
        content.addSubview(cancelBtn)

        let selBtn = NSButton(title: "Select", target: nil, action: nil)
        selBtn.translatesAutoresizingMaskIntoConstraints = false
        selBtn.bezelStyle = .rounded
        selBtn.keyEquivalent = "\r"
        content.addSubview(selBtn)
        self.selectButton = selBtn

        NSLayoutConstraint.activate([
            up.leadingAnchor.constraint(equalTo: content.leadingAnchor, constant: 16),
            up.topAnchor.constraint(equalTo: content.topAnchor, constant: 14),
            up.widthAnchor.constraint(equalToConstant: 48),

            refresh.trailingAnchor.constraint(equalTo: content.trailingAnchor, constant: -16),
            refresh.centerYAnchor.constraint(equalTo: up.centerYAnchor),
            refresh.widthAnchor.constraint(equalToConstant: 64),

            pathLbl.leadingAnchor.constraint(equalTo: up.trailingAnchor, constant: 10),
            pathLbl.trailingAnchor.constraint(equalTo: refresh.leadingAnchor, constant: -10),
            pathLbl.centerYAnchor.constraint(equalTo: up.centerYAnchor),

            scroll.leadingAnchor.constraint(equalTo: content.leadingAnchor, constant: 16),
            scroll.trailingAnchor.constraint(equalTo: content.trailingAnchor, constant: -16),
            scroll.topAnchor.constraint(equalTo: up.bottomAnchor, constant: 10),
            scroll.bottomAnchor.constraint(equalTo: st.topAnchor, constant: -8),

            st.leadingAnchor.constraint(equalTo: content.leadingAnchor, constant: 16),
            st.trailingAnchor.constraint(equalTo: content.trailingAnchor, constant: -16),
            st.bottomAnchor.constraint(equalTo: selBtn.topAnchor, constant: -10),

            selBtn.trailingAnchor.constraint(equalTo: content.trailingAnchor, constant: -16),
            selBtn.bottomAnchor.constraint(equalTo: content.bottomAnchor, constant: -14),
            selBtn.widthAnchor.constraint(equalToConstant: 82),

            cancelBtn.trailingAnchor.constraint(equalTo: selBtn.leadingAnchor, constant: -8),
            cancelBtn.centerYAnchor.constraint(equalTo: selBtn.centerYAnchor),
            cancelBtn.widthAnchor.constraint(equalToConstant: 76)
        ])

        super.init()

        p.onToggleHidden = { [weak self] in
            self?.toggleHiddenFiles()
        }

        up.target = self
        up.action = #selector(goUp)
        refresh.target = self
        refresh.action = #selector(refreshListing)
        cancelBtn.target = self
        cancelBtn.action = #selector(cancelSheet)
        selBtn.target = self
        selBtn.action = #selector(confirmSelection)
        ov.dataSource = self
        ov.delegate = self
        ov.target = self
        ov.doubleAction = #selector(doubleClickedRow)

        p.layoutIfNeeded()
        ov.sizeToFit()

        loadRootDirectory(self.currentPath, allowFallbackToParent: true)
    }

    private func iconForNode(_ node: RemoteNode) -> NSImage {
        if node.isPlaceholder {
            return NSImage()
        }
        if node.isDirectory {
            if let cached = iconCache["__dir__"] {
                return cached
            }
            let img = NSWorkspace.shared.icon(for: .folder)
            img.size = NSSize(width: 16, height: 16)
            iconCache["__dir__"] = img
            return img
        }
        let ext = (node.name as NSString).pathExtension.lowercased()
        let key = "ext:\(ext)"
        if let cached = iconCache[key] {
            return cached
        }
        let type = (!ext.isEmpty ? UTType(filenameExtension: ext) : nil) ?? .data
        let img = NSWorkspace.shared.icon(for: type)
        img.size = NSSize(width: 16, height: 16)
        iconCache[key] = img
        return img
    }

    private func joinPath(parent: String, child: String) -> String {
        if parent == "/" {
            return "/\(child)"
        }
        return "\(parent)/\(child)"
    }

    private func makeNodes(from entries: [RemoteEntry], parentPath: String) -> [RemoteNode] {
        return entries.map { entry in
            RemoteNode(
                name: entry.name,
                fullPath: joinPath(parent: parentPath, child: entry.name),
                isDirectory: entry.isDirectory,
                sizeBytes: entry.sizeBytes
            )
        }
    }

    private func toggleHiddenFiles() {
        showHidden.toggle()
        loadRootDirectory(currentPath, allowFallbackToParent: false)
    }

    private func collectExpandedPaths() -> Set<String> {
        var expanded: Set<String> = []
        let rows = outlineView.numberOfRows
        for row in 0..<rows {
            guard let node = outlineView.item(atRow: row) as? RemoteNode,
                  node.isDirectory,
                  !node.isPlaceholder,
                  outlineView.isItemExpanded(node) else { continue }
            expanded.insert(node.fullPath)
        }
        return expanded
    }

    private func currentSelectedPath() -> String? {
        let row = outlineView.selectedRow
        guard row >= 0,
              let node = outlineView.item(atRow: row) as? RemoteNode,
              !node.isPlaceholder else { return nil }
        return node.fullPath
    }

    private func deviceReadinessError(adbPath: String, serial: String) -> String? {
        do {
            let devs = try AdbClient.listDevices(adbPath: adbPath)
            if let match = devs.first(where: { $0.serial == serial }) {
                if match.isReady { return nil }
                if match.state == "unauthorized" {
                    return AdbError.deviceUnauthorized(serial).localizedDescription
                }
                if match.state == "offline" {
                    return AdbError.deviceOffline(serial).localizedDescription
                }
                return "Device \(serial) is \(match.state)."
            }
            if let unauth = devs.first(where: { $0.state == "unauthorized" }) {
                return AdbError.deviceUnauthorized(unauth.serial).localizedDescription
            }
            if let offline = devs.first(where: { $0.state == "offline" }) {
                return AdbError.deviceOffline(offline.serial).localizedDescription
            }
            return AdbError.noDeviceConnected.localizedDescription
        } catch {
            return error.localizedDescription
        }
    }

    private func loadRootDirectory(
        _ path: String,
        allowFallbackToParent: Bool,
        checkDevice: Bool = false,
        preserveExpanded: Set<String> = [],
        preserveSelected: String? = nil
    ) {
        let normalized = path.isEmpty ? "/" : path
        loadGeneration += 1
        let gen = loadGeneration
        currentPath = normalized
        pathLabel.stringValue = normalized
        upButton.isEnabled = (normalized != "/")
        refreshButton.isEnabled = false
        statusLabel.textColor = .secondaryLabelColor
        statusLabel.stringValue = "Loading..."
        rootNodes = []
        outlineView.reloadData()

        let adb = adbPath
        let dev = serial
        let includeHidden = showHidden
        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            if checkDevice, let errMsg = self?.deviceReadinessError(adbPath: adb, serial: dev) {
                DispatchQueue.main.async {
                    guard let self = self, self.loadGeneration == gen else { return }
                    self.deviceUnavailable = true
                    self.refreshButton.isEnabled = true
                    self.selectButton.isEnabled = false
                    self.upButton.isEnabled = false
                    self.rootNodes = []
                    self.outlineView.reloadData()
                    self.statusLabel.textColor = .systemOrange
                    self.statusLabel.stringValue = errMsg
                }
                return
            }
            do {
                let entries = try AdbClient.listRemoteEntries(
                    adbPath: adb,
                    serial: dev,
                    remotePath: normalized,
                    includeHidden: includeHidden
                )
                DispatchQueue.main.async {
                    guard let self = self, self.loadGeneration == gen else { return }
                    self.deviceUnavailable = false
                    self.refreshButton.isEnabled = true
                    self.selectButton.isEnabled = true
                    self.upButton.isEnabled = (normalized != "/")
                    self.rootNodes = self.makeNodes(from: entries, parentPath: normalized)
                    self.outlineView.reloadData()
                    self.restoreTreeState(
                        nodes: self.rootNodes,
                        expandedPaths: preserveExpanded,
                        selectedPath: preserveSelected,
                        generation: gen
                    )
                    self.updateSelectionStatus()
                }
            } catch {
                let devErr = self?.deviceReadinessError(adbPath: adb, serial: dev)
                DispatchQueue.main.async {
                    guard let self = self, self.loadGeneration == gen else { return }
                    self.refreshButton.isEnabled = true
                    if allowFallbackToParent && normalized != "/" && devErr == nil {
                        let parent = (normalized as NSString).deletingLastPathComponent
                        self.loadRootDirectory(parent.isEmpty ? "/storage/emulated/0" : parent, allowFallbackToParent: false)
                        return
                    }
                    if let devErr = devErr {
                        self.deviceUnavailable = true
                        self.selectButton.isEnabled = false
                        self.upButton.isEnabled = false
                        self.statusLabel.textColor = .systemOrange
                        self.statusLabel.stringValue = devErr
                        return
                    }
                    self.statusLabel.textColor = .systemOrange
                    self.statusLabel.stringValue = error.localizedDescription
                }
            }
        }
    }

    private func restoreTreeState(
        nodes: [RemoteNode],
        expandedPaths: Set<String>,
        selectedPath: String?,
        generation gen: Int
    ) {
        if let target = selectedPath {
            for node in nodes where node.fullPath == target {
                let row = outlineView.row(forItem: node)
                if row >= 0 {
                    outlineView.selectRowIndexes(IndexSet(integer: row), byExtendingSelection: false)
                }
                break
            }
        }
        guard !expandedPaths.isEmpty else { return }
        for node in nodes where node.isDirectory && expandedPaths.contains(node.fullPath) {
            loadChildren(for: node, expandAfterLoad: true, expandedPaths: expandedPaths, selectedPath: selectedPath, generation: gen)
        }
    }

    private func loadChildren(
        for node: RemoteNode,
        expandAfterLoad: Bool = false,
        expandedPaths: Set<String> = [],
        selectedPath: String? = nil,
        generation expectedGen: Int? = nil
    ) {
        guard node.isDirectory, !node.isLoading else { return }
        node.isLoading = true
        node.children = [RemoteNode.placeholder("Loading...")]

        let gen = expectedGen ?? loadGeneration
        let adb = adbPath
        let dev = serial
        let targetPath = node.fullPath
        let includeHidden = showHidden

        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            do {
                let entries = try AdbClient.listRemoteEntries(
                    adbPath: adb,
                    serial: dev,
                    remotePath: targetPath,
                    includeHidden: includeHidden
                )
                DispatchQueue.main.async {
                    guard let self = self, self.loadGeneration == gen else { return }
                    node.isLoading = false
                    let kids = self.makeNodes(from: entries, parentPath: targetPath)
                    node.children = kids
                    self.outlineView.reloadItem(node, reloadChildren: true)
                    if expandAfterLoad {
                        self.outlineView.expandItem(node)
                        self.restoreTreeState(
                            nodes: kids,
                            expandedPaths: expandedPaths,
                            selectedPath: selectedPath,
                            generation: gen
                        )
                    }
                    self.updateSelectionStatus()
                }
            } catch {
                let devErr = self?.deviceReadinessError(adbPath: adb, serial: dev)
                DispatchQueue.main.async {
                    guard let self = self, self.loadGeneration == gen else { return }
                    node.isLoading = false
                    if let devErr = devErr {
                        self.deviceUnavailable = true
                        self.selectButton.isEnabled = false
                        self.upButton.isEnabled = false
                        self.rootNodes = []
                        self.outlineView.reloadData()
                        self.statusLabel.textColor = .systemOrange
                        self.statusLabel.stringValue = devErr
                        return
                    }
                    node.children = [RemoteNode.placeholder("Unreadable folder")]
                    self.outlineView.reloadItem(node, reloadChildren: true)
                }
            }
        }
    }

    private func updateSelectionStatus() {
        if deviceUnavailable { return }
        statusLabel.textColor = .secondaryLabelColor
        let row = outlineView.selectedRow
        if row >= 0, let node = outlineView.item(atRow: row) as? RemoteNode, !node.isPlaceholder {
            if node.isDirectory {
                statusLabel.stringValue = "Folder: \(node.name)"
            } else {
                statusLabel.stringValue = "File: \(node.name) (\(CoreLogic.formatBytes(node.sizeBytes)))"
            }
            return
        }
        if rootNodes.isEmpty {
            statusLabel.stringValue = "Empty folder. Click Select to use this folder."
        } else {
            statusLabel.stringValue = "Click triangle to expand, double-click folder to open."
        }
    }

    @objc private func refreshListing() {
        let expanded = collectExpandedPaths()
        let selected = currentSelectedPath()
        loadRootDirectory(
            currentPath,
            allowFallbackToParent: false,
            checkDevice: true,
            preserveExpanded: expanded,
            preserveSelected: selected
        )
    }

    @objc private func goUp() {
        let parent = (currentPath as NSString).deletingLastPathComponent
        loadRootDirectory(parent.isEmpty ? "/" : parent, allowFallbackToParent: false, checkDevice: true)
    }

    @objc private func doubleClickedRow() {
        let row = outlineView.clickedRow
        guard row >= 0, let node = outlineView.item(atRow: row) as? RemoteNode, !node.isPlaceholder else { return }
        if node.isDirectory {
            loadRootDirectory(node.fullPath, allowFallbackToParent: false)
        } else {
            confirmSelection()
        }
    }

    @objc private func cancelSheet() {
        panel.sheetParent?.endSheet(panel, returnCode: .cancel)
    }

    @objc private func confirmSelection() {
        let row = outlineView.selectedRow
        let chosen: String
        if row >= 0, let node = outlineView.item(atRow: row) as? RemoteNode, !node.isPlaceholder {
            chosen = node.fullPath
        } else {
            chosen = currentPath
        }
        panel.sheetParent?.endSheet(panel, returnCode: .OK)
        onSelect(chosen)
    }

    // MARK: NSOutlineViewDataSource

    func outlineView(_ outlineView: NSOutlineView, numberOfChildrenOfItem item: Any?) -> Int {
        if item == nil {
            return rootNodes.count
        }
        guard let node = item as? RemoteNode else { return 0 }
        return node.children?.count ?? 0
    }

    func outlineView(_ outlineView: NSOutlineView, child index: Int, ofItem item: Any?) -> Any {
        if item == nil {
            return rootNodes[index]
        }
        let node = item as! RemoteNode
        return node.children![index]
    }

    func outlineView(_ outlineView: NSOutlineView, isItemExpandable item: Any) -> Bool {
        guard let node = item as? RemoteNode else { return false }
        return node.isDirectory && !node.isPlaceholder
    }

    // MARK: NSOutlineViewDelegate

    func outlineViewItemWillExpand(_ notification: Notification) {
        guard let node = notification.userInfo?["NSObject"] as? RemoteNode else { return }
        if node.children == nil {
            loadChildren(for: node)
        }
    }

    func outlineView(_ outlineView: NSOutlineView, shouldSelectItem item: Any) -> Bool {
        guard let node = item as? RemoteNode else { return false }
        return !node.isPlaceholder
    }

    func outlineViewSelectionDidChange(_ notification: Notification) {
        updateSelectionStatus()
    }

    func outlineView(_ outlineView: NSOutlineView, viewFor tableColumn: NSTableColumn?, item: Any) -> NSView? {
        guard let node = item as? RemoteNode else { return nil }
        let colId = tableColumn?.identifier.rawValue ?? "name"

        if colId == "size" {
            let id = NSUserInterfaceItemIdentifier("remoteSize")
            let cell: RemoteSizeCellView
            if let existing = outlineView.makeView(withIdentifier: id, owner: self) as? RemoteSizeCellView {
                cell = existing
            } else {
                cell = RemoteSizeCellView(frame: .zero)
                cell.identifier = id
            }
            if node.isPlaceholder || node.isDirectory {
                cell.sizeLabel.stringValue = ""
            } else {
                cell.sizeLabel.stringValue = CoreLogic.formatBytes(node.sizeBytes)
            }
            return cell
        }

        let id = NSUserInterfaceItemIdentifier("remoteName")
        let cell: RemoteNameCellView
        if let existing = outlineView.makeView(withIdentifier: id, owner: self) as? RemoteNameCellView {
            cell = existing
        } else {
            cell = RemoteNameCellView(frame: .zero)
            cell.identifier = id
        }

        if node.isPlaceholder {
            cell.iconView.image = nil
            cell.nameLabel.stringValue = node.name
            cell.nameLabel.textColor = .tertiaryLabelColor
        } else {
            cell.iconView.image = iconForNode(node)
            cell.nameLabel.stringValue = node.name
            cell.nameLabel.textColor = .labelColor
        }
        return cell
    }
}

// Isolated adbpull module: owns the Android transfer window, Finder-style
// browser sheet, UserDefaults migration, and per-module quit/cancel lifecycle.
// Closing the window hides it without cancelling an active transfer.
final class AdbPullWindowController: NSObject, NSWindowDelegate, AppModule {
    let moduleId = "adbpull"
    let menuTitle = "adbpull"
    var onWindowStateChanged: (() -> Void)?

    private(set) var window: NSWindow?
    private var activeBrowser: RemoteBrowserSheet?

    private var deviceLabel: NSTextField!
    private var devicePopup: NSPopUpButton!
    private var refreshButton: NSButton!

    private var originField: NSTextField!
    private var swapButton: NSButton!
    private var browseButton: NSButton!
    private var destField: NSTextField!
    private var chooseButton: NSButton!

    private var preserveCheck: NSButton!
    private var maintainStructureCheck: NSButton!
    private var skipNomediaCheck: NSButton!
    private var verifyCheck: NSButton!

    private var progressBar: NSProgressIndicator!
    private var statusLabel: NSTextField!

    private var transferButton: NSButton!
    private var cancelButton: NSButton!
    private var quitButton: NSButton!

    private var adbPath: String?
    private var devices: [AdbDevice] = []
    private var selectedSerial: String?
    private var isRunning = false
    private let tracker = ProcessTracker()

    private let flatHintText = "Pulls folder contents without nesting, or a single file directly into destination. Source files on the phone are never modified or deleted."
    private let nestedHintText = "Keeps the origin folder inside destination when copying a folder, or places a single file directly. Source files on the phone are never modified or deleted."

    private var currentIdleHintText: String {
        (maintainStructureCheck?.state == .on) ? nestedHintText : flatHintText
    }

    var isWindowVisible: Bool {
        window?.isVisible == true
    }

    var hasActiveWork: Bool {
        isRunning
    }

    var activeWorkQuitWarning: String? {
        "Quitting now will cancel the active Android transfer and stop pathp. Source files on the phone remain untouched."
    }

    func start() {
        migrateLegacyUserDefaultsIfNeeded()
    }

    private func migrateLegacyUserDefaultsIfNeeded() {
        let defaults = UserDefaults.standard
        guard defaults.object(forKey: AdbPullPrefKey.origin) == nil,
              let old = defaults.persistentDomain(forName: "com.gefaass.pathcop") else {
            return
        }
        for (key, value) in old where key.hasPrefix("adbpull.") {
            defaults.set(value, forKey: key)
        }
    }

    func showWindow() {
        NSApp.setActivationPolicy(.regular)
        if let existing = window {
            existing.makeKeyAndOrderFront(nil)
            NSApp.activate(ignoringOtherApps: true)
            if !isRunning {
                refreshDevices()
            }
            return
        }
        buildWindow()
        refreshDevices()
    }

    func cancelActiveWork() {
        if isRunning {
            tracker.cancelAll()
        }
    }

    func stopForAppTermination(isSystemShutdown: Bool) {
        cancelActiveWork()
    }

    func windowWillClose(_ notification: Notification) {
        window?.orderOut(nil)
        onWindowStateChanged?()
    }

    private func buildWindow() {
        let defaults = UserDefaults.standard
        defaults.register(defaults: [
            AdbPullPrefKey.origin: "/storage/emulated/0",
            AdbPullPrefKey.destination: "",
            AdbPullPrefKey.preserveTimestamps: true,
            AdbPullPrefKey.maintainFolderStructure: false,
            AdbPullPrefKey.skipNomedia: true,
            AdbPullPrefKey.verifySha256: true
        ])

        let w = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 340, height: 434),
            styleMask: [.titled, .closable, .miniaturizable],
            backing: .buffered,
            defer: false
        )
        w.title = "adbpull"
        w.appearance = NSAppearance(named: .darkAqua)
        w.delegate = self
        w.isReleasedWhenClosed = false
        w.center()

        let cv = w.contentView!

        let header = NSTextField(labelWithString: "Android transfer")
        header.font = .boldSystemFont(ofSize: 13)
        header.frame = NSRect(x: 20, y: 396, width: 220, height: 18)
        cv.addSubview(header)

        let refresh = NSButton(title: "Refresh", target: self, action: #selector(refreshDevices))
        refresh.frame = NSRect(x: 254, y: 393, width: 66, height: 22)
        refresh.bezelStyle = .rounded
        refresh.controlSize = .small
        cv.addSubview(refresh)
        self.refreshButton = refresh

        let devLbl = NSTextField(labelWithString: "Checking for Android device...")
        devLbl.font = .systemFont(ofSize: 11)
        devLbl.textColor = .secondaryLabelColor
        devLbl.lineBreakMode = .byTruncatingTail
        devLbl.frame = NSRect(x: 20, y: 379, width: 300, height: 15)
        cv.addSubview(devLbl)
        self.deviceLabel = devLbl

        let devPop = NSPopUpButton(frame: NSRect(x: 18, y: 374, width: 304, height: 22), pullsDown: false)
        devPop.controlSize = .small
        devPop.font = .systemFont(ofSize: 11)
        devPop.target = self
        devPop.action = #selector(deviceSelectionChanged)
        devPop.isHidden = true
        cv.addSubview(devPop)
        self.devicePopup = devPop

        let origTitle = NSTextField(labelWithString: "Origin (Android)")
        origTitle.font = .systemFont(ofSize: 11)
        origTitle.textColor = .secondaryLabelColor
        origTitle.sizeToFit()
        origTitle.frame = NSRect(x: 20, y: 350, width: origTitle.frame.width, height: 15)
        cv.addSubview(origTitle)

        let swap = NSButton(frame: NSRect(x: origTitle.frame.maxX + 6, y: 348, width: 20, height: 18))
        swap.bezelStyle = .rounded
        swap.controlSize = .mini
        swap.isBordered = true
        swap.image = NSImage(systemSymbolName: "arrow.up.arrow.down", accessibilityDescription: "Swap Origin and Destination")
        swap.imagePosition = .imageOnly
        swap.toolTip = "Swap Origin and Destination"
        swap.target = self
        swap.action = #selector(swapOriginAndDestination)
        cv.addSubview(swap)
        self.swapButton = swap

        let origField = NSTextField(frame: NSRect(x: 20, y: 320, width: 220, height: 22))
        origField.font = .systemFont(ofSize: 12)
        origField.placeholderString = "/storage/emulated/0/Documents/..."
        origField.stringValue = defaults.string(forKey: AdbPullPrefKey.origin) ?? "/storage/emulated/0"
        origField.lineBreakMode = .byTruncatingHead
        cv.addSubview(origField)
        self.originField = origField

        let browse = NSButton(title: "Browse...", target: self, action: #selector(browseOrigin))
        browse.frame = NSRect(x: 246, y: 319, width: 74, height: 24)
        browse.bezelStyle = .rounded
        browse.controlSize = .small
        cv.addSubview(browse)
        self.browseButton = browse

        let destTitle = NSTextField(labelWithString: "Destination (Mac or drive)")
        destTitle.font = .systemFont(ofSize: 11)
        destTitle.textColor = .secondaryLabelColor
        destTitle.frame = NSRect(x: 20, y: 294, width: 300, height: 15)
        cv.addSubview(destTitle)

        let dstField = NSTextField(frame: NSRect(x: 20, y: 268, width: 220, height: 22))
        dstField.font = .systemFont(ofSize: 12)
        dstField.placeholderString = "/Volumes/..."
        dstField.stringValue = defaults.string(forKey: AdbPullPrefKey.destination) ?? ""
        dstField.lineBreakMode = .byTruncatingHead
        cv.addSubview(dstField)
        self.destField = dstField

        let choose = NSButton(title: "Choose...", target: self, action: #selector(chooseDestination))
        choose.frame = NSRect(x: 246, y: 267, width: 74, height: 24)
        choose.bezelStyle = .rounded
        choose.controlSize = .small
        cv.addSubview(choose)
        self.chooseButton = choose

        let preserve = NSButton(checkboxWithTitle: "Preserve timestamps (adb pull -a)", target: self, action: #selector(saveOptions))
        preserve.frame = NSRect(x: 20, y: 232, width: 300, height: 20)
        preserve.state = defaults.bool(forKey: AdbPullPrefKey.preserveTimestamps) ? .on : .off
        cv.addSubview(preserve)
        self.preserveCheck = preserve

        let maintain = NSButton(checkboxWithTitle: "Maintain folder-structure", target: self, action: #selector(maintainStructureChanged))
        maintain.frame = NSRect(x: 20, y: 210, width: 300, height: 20)
        maintain.state = defaults.bool(forKey: AdbPullPrefKey.maintainFolderStructure) ? .on : .off
        cv.addSubview(maintain)
        self.maintainStructureCheck = maintain

        let skipNm = NSButton(checkboxWithTitle: "Skip .nomedia", target: self, action: #selector(saveOptions))
        skipNm.frame = NSRect(x: 20, y: 188, width: 300, height: 20)
        skipNm.state = defaults.bool(forKey: AdbPullPrefKey.skipNomedia) ? .on : .off
        cv.addSubview(skipNm)
        self.skipNomediaCheck = skipNm

        let verify = NSButton(checkboxWithTitle: "Verify SHA-256 after transfer", target: self, action: #selector(saveOptions))
        verify.frame = NSRect(x: 20, y: 166, width: 300, height: 20)
        verify.state = defaults.bool(forKey: AdbPullPrefKey.verifySha256) ? .on : .off
        cv.addSubview(verify)
        self.verifyCheck = verify

        let bar = NSProgressIndicator(frame: NSRect(x: 20, y: 138, width: 300, height: 18))
        bar.style = .bar
        bar.controlSize = .regular
        bar.isIndeterminate = true
        bar.minValue = 0.0
        bar.maxValue = 1.0
        bar.isHidden = true
        cv.addSubview(bar)
        self.progressBar = bar

        let status = NSTextField(wrappingLabelWithString: currentIdleHintText)
        status.frame = NSRect(x: 20, y: 56, width: 300, height: 74)
        status.font = .systemFont(ofSize: 11)
        status.textColor = .secondaryLabelColor
        cv.addSubview(status)
        self.statusLabel = status

        let transfer = NSButton(title: "Transfer", target: self, action: #selector(startTransfer))
        transfer.frame = NSRect(x: 20, y: 16, width: 88, height: 28)
        transfer.bezelStyle = .rounded
        transfer.keyEquivalent = "\r"
        cv.addSubview(transfer)
        self.transferButton = transfer

        let cancel = NSButton(title: "Cancel", target: self, action: #selector(cancelTransfer))
        cancel.frame = NSRect(x: 114, y: 16, width: 72, height: 28)
        cancel.bezelStyle = .rounded
        cancel.isEnabled = false
        cv.addSubview(cancel)
        self.cancelButton = cancel

        let quit = NSButton(title: "Quit adbpull", target: self, action: #selector(quitAdbPullOnly))
        quit.frame = NSRect(x: 214, y: 16, width: 106, height: 28)
        quit.bezelStyle = .rounded
        cv.addSubview(quit)
        self.quitButton = quit

        self.window = w
        w.makeKeyAndOrderFront(nil)
        w.makeFirstResponder(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    @objc private func quitAdbPullOnly() {
        if isRunning {
            let alert = NSAlert()
            alert.alertStyle = .warning
            alert.messageText = "Transfer in progress"
            alert.informativeText = "Quitting adbpull will cancel the active Android transfer. Source files on the phone remain untouched."
            alert.addButton(withTitle: "Cancel transfer and quit")
            alert.addButton(withTitle: "Keep running")
            alert.window.appearance = NSAppearance(named: .darkAqua)
            if alert.runModal() != .alertFirstButtonReturn {
                return
            }
            tracker.cancelAll()
        }
        isRunning = false
        progressBar.stopAnimation(nil)
        progressBar.isHidden = true
        setStatus(currentIdleHintText, isError: false)
        devices = []
        selectedSerial = nil
        updateControls()
        window?.orderOut(nil)
        onWindowStateChanged?()
    }

    @objc private func swapOriginAndDestination() {
        guard !isRunning else { return }
        let oldOrigin = originField.stringValue
        originField.stringValue = destField.stringValue
        destField.stringValue = oldOrigin
        saveOptions()
        if let err = CoreLogic.validatePullPaths(origin: originField.stringValue, destination: destField.stringValue) {
            setStatus(err, isError: true)
        } else {
            setStatus(currentIdleHintText, isError: false)
        }
    }

    @objc private func maintainStructureChanged() {
        saveOptions()
        if !isRunning && (statusLabel.stringValue == flatHintText || statusLabel.stringValue == nestedHintText) {
            setStatus(currentIdleHintText, isError: false)
        }
    }

    @objc private func saveOptions() {
        let defaults = UserDefaults.standard
        defaults.set(originField.stringValue, forKey: AdbPullPrefKey.origin)
        defaults.set(destField.stringValue, forKey: AdbPullPrefKey.destination)
        defaults.set(preserveCheck.state == .on, forKey: AdbPullPrefKey.preserveTimestamps)
        defaults.set(maintainStructureCheck.state == .on, forKey: AdbPullPrefKey.maintainFolderStructure)
        defaults.set(skipNomediaCheck.state == .on, forKey: AdbPullPrefKey.skipNomedia)
        defaults.set(verifyCheck.state == .on, forKey: AdbPullPrefKey.verifySha256)
    }

    @objc private func refreshDevices() {
        if isRunning { return }
        refreshButton.isEnabled = false
        deviceLabel.isHidden = false
        devicePopup.isHidden = true
        deviceLabel.textColor = .secondaryLabelColor
        deviceLabel.stringValue = "Checking for Android device..."

        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            guard let path = AdbClient.findAdbPath() else {
                DispatchQueue.main.async {
                    self?.applyDeviceState(adbPath: nil, devices: [], error: AdbError.adbNotFound.localizedDescription)
                }
                return
            }
            do {
                let devs = try AdbClient.listDevices(adbPath: path)
                DispatchQueue.main.async {
                    self?.applyDeviceState(adbPath: path, devices: devs, error: nil)
                }
            } catch {
                DispatchQueue.main.async {
                    self?.applyDeviceState(adbPath: path, devices: [], error: error.localizedDescription)
                }
            }
        }
    }

    private func applyDeviceState(adbPath: String?, devices: [AdbDevice], error: String?) {
        self.adbPath = adbPath
        self.devices = devices
        refreshButton.isEnabled = !isRunning

        if let error = error {
            selectedSerial = nil
            devicePopup.isHidden = true
            deviceLabel.isHidden = false
            deviceLabel.textColor = .systemOrange
            deviceLabel.stringValue = error
            updateControls()
            return
        }

        let ready = devices.filter { $0.isReady }
        if ready.isEmpty {
            selectedSerial = nil
            devicePopup.isHidden = true
            deviceLabel.isHidden = false
            deviceLabel.textColor = .systemOrange
            if let unauth = devices.first(where: { $0.state == "unauthorized" }) {
                deviceLabel.stringValue = AdbError.deviceUnauthorized(unauth.serial).localizedDescription
            } else if let offline = devices.first(where: { $0.state == "offline" }) {
                deviceLabel.stringValue = AdbError.deviceOffline(offline.serial).localizedDescription
            } else {
                deviceLabel.stringValue = AdbError.noDeviceConnected.localizedDescription
            }
            updateControls()
            return
        }

        if ready.count == 1 {
            selectedSerial = ready[0].serial
            devicePopup.isHidden = true
            deviceLabel.isHidden = false
            deviceLabel.textColor = .secondaryLabelColor
            deviceLabel.stringValue = "Connected: \(ready[0].shortName)"
        } else {
            deviceLabel.isHidden = true
            devicePopup.isHidden = false
            devicePopup.removeAllItems()
            for dev in ready {
                devicePopup.addItem(withTitle: dev.displayName)
            }
            if let prev = selectedSerial, let idx = ready.firstIndex(where: { $0.serial == prev }) {
                devicePopup.selectItem(at: idx)
            } else {
                devicePopup.selectItem(at: 0)
                selectedSerial = ready[0].serial
            }
        }
        updateControls()
    }

    @objc private func deviceSelectionChanged() {
        let ready = devices.filter { $0.isReady }
        let idx = devicePopup.indexOfSelectedItem
        if idx >= 0 && idx < ready.count {
            selectedSerial = ready[idx].serial
        }
    }

    private func updateControls() {
        let hasDevice = (adbPath != nil && selectedSerial != nil)
        originField.isEnabled = !isRunning
        swapButton.isEnabled = !isRunning
        destField.isEnabled = !isRunning
        browseButton.isEnabled = !isRunning && hasDevice
        chooseButton.isEnabled = !isRunning
        preserveCheck.isEnabled = !isRunning
        maintainStructureCheck.isEnabled = !isRunning
        skipNomediaCheck.isEnabled = !isRunning
        verifyCheck.isEnabled = !isRunning
        refreshButton.isEnabled = !isRunning
        devicePopup.isEnabled = !isRunning
        transferButton.isEnabled = !isRunning && hasDevice
        cancelButton.isEnabled = isRunning
    }

    @objc private func browseOrigin() {
        guard let window = window, let adb = adbPath, let serial = selectedSerial else { return }
        let initial = originField.stringValue.trimmingCharacters(in: .whitespacesAndNewlines)
        let browser = RemoteBrowserSheet(adbPath: adb, serial: serial, initialPath: initial) { [weak self] picked in
            self?.originField.stringValue = picked
            self?.saveOptions()
            self?.activeBrowser = nil
        }
        self.activeBrowser = browser
        window.beginSheet(browser.panel) { [weak self] _ in
            self?.activeBrowser = nil
        }
    }

    @objc private func chooseDestination() {
        guard let window = window else { return }
        let panel = NSOpenPanel()
        panel.canChooseFiles = false
        panel.canChooseDirectories = true
        panel.canCreateDirectories = true
        panel.allowsMultipleSelection = false
        panel.prompt = "Select"

        let current = destField.stringValue.trimmingCharacters(in: .whitespacesAndNewlines)
        if !current.isEmpty, FileManager.default.fileExists(atPath: current) {
            panel.directoryURL = URL(fileURLWithPath: current)
        }

        panel.beginSheetModal(for: window) { [weak self] response in
            guard response == .OK, let url = panel.url else { return }
            self?.destField.stringValue = url.path
            self?.saveOptions()
        }
    }

    @objc private func startTransfer() {
        guard !isRunning else { return }
        guard let adb = adbPath, let serial = selectedSerial else {
            setStatus("Connect and authorize an Android device first.", isError: true)
            return
        }

        let origin = originField.stringValue.trimmingCharacters(in: .whitespacesAndNewlines)
        let destination = destField.stringValue.trimmingCharacters(in: .whitespacesAndNewlines)
        if origin.isEmpty {
            setStatus("Pick or enter an Origin folder or file on the Android device.", isError: true)
            return
        }
        if destination.isEmpty {
            setStatus("Choose a Destination folder on your Mac or drive.", isError: true)
            return
        }
        if let pathError = CoreLogic.validatePullPaths(origin: origin, destination: destination) {
            setStatus(pathError, isError: true)
            return
        }

        saveOptions()
        let options = TransferOptions(
            preserveTimestamps: preserveCheck.state == .on,
            maintainFolderStructure: maintainStructureCheck.state == .on,
            skipNomedia: skipNomediaCheck.state == .on,
            verifySha256: verifyCheck.state == .on
        )

        isRunning = true
        tracker.reset()
        updateControls()
        showProgress(fraction: nil)
        setStatus("Scanning source and checking free space...", isError: false)

        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            guard let self = self else { return }
            do {
                let preflight = try TransferEngine.preflight(
                    adbPath: adb,
                    serial: serial,
                    originPath: origin,
                    destinationPath: destination,
                    options: options,
                    tracker: self.tracker
                )

                if !preflight.ntfsIssues.isEmpty {
                    let proceed = self.confirmNtfsWarning(preflight: preflight)
                    if !proceed {
                        DispatchQueue.main.async {
                            self.finishTransfer(message: "Transfer cancelled before copying.", isError: false)
                        }
                        return
                    }
                }

                let summary = try TransferEngine.execute(
                    adbPath: adb,
                    serial: serial,
                    originPath: origin,
                    destinationPath: destination,
                    preflight: preflight,
                    options: options,
                    tracker: self.tracker
                ) { progress in
                    DispatchQueue.main.async {
                        self.showProgress(fraction: progress.fraction)
                        self.setStatus(progress.detail, isError: false)
                    }
                }

                DispatchQueue.main.async {
                    self.finishTransfer(message: summary, isError: false)
                }
            } catch AdbError.cancelled {
                DispatchQueue.main.async {
                    self.finishTransfer(message: "Cancelled. Source files on the phone were not modified.", isError: false)
                }
            } catch {
                DispatchQueue.main.async {
                    self.finishTransfer(message: error.localizedDescription, isError: true)
                }
            }
        }
    }

    private func confirmNtfsWarning(preflight: PreflightResult) -> Bool {
        var accepted = false
        let sema = DispatchSemaphore(value: 0)
        DispatchQueue.main.async {
            let count = preflight.ntfsIssues.count
            let sample = preflight.ntfsIssues.prefix(4).map {
                "\($0.relPath) (\($0.reasons.joined(separator: ", ")))"
            }.joined(separator: "\n")
            let extra = count > 4 ? "\n...and \(count - 4) more." : ""

            let alert = NSAlert()
            alert.alertStyle = .warning
            alert.messageText = "NTFS-unfriendly filenames found"
            alert.informativeText = "Found \(count) path(s) with characters or trailing dots/spaces that Windows NTFS rejects (destination fs: \(preflight.destinationFsType)). Nothing will be renamed.\n\n\(sample)\(extra)"
            alert.addButton(withTitle: "Continue")
            alert.addButton(withTitle: "Cancel")
            alert.window.appearance = NSAppearance(named: .darkAqua)
            accepted = (alert.runModal() == .alertFirstButtonReturn)
            sema.signal()
        }
        sema.wait()
        return accepted
    }

    @objc private func cancelTransfer() {
        guard isRunning else { return }
        cancelButton.isEnabled = false
        setStatus("Cancelling...", isError: false)
        tracker.cancelAll()
    }

    private func showProgress(fraction: Double?) {
        progressBar.isHidden = false
        if let f = fraction {
            if progressBar.isIndeterminate {
                progressBar.stopAnimation(nil)
                progressBar.isIndeterminate = false
            }
            progressBar.doubleValue = f
            progressBar.startAnimation(nil)
        } else {
            if !progressBar.isIndeterminate {
                progressBar.stopAnimation(nil)
                progressBar.isIndeterminate = true
            }
            progressBar.startAnimation(nil)
        }
    }

    private func setStatus(_ text: String, isError: Bool) {
        statusLabel.stringValue = text
        statusLabel.textColor = isError ? .systemRed : .secondaryLabelColor
    }

    private func finishTransfer(message: String, isError: Bool) {
        isRunning = false
        progressBar.stopAnimation(nil)
        progressBar.isHidden = true
        setStatus(message, isError: isError)
        updateControls()
    }
}
