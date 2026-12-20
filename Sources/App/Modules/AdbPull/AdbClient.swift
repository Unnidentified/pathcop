import Foundation

enum AdbError: LocalizedError {
    case adbNotFound
    case noDeviceConnected
    case deviceUnauthorized(String)
    case deviceOffline(String)
    case commandFailed(String)
    case cancelled

    var errorDescription: String? {
        switch self {
        case .adbNotFound:
            return "adb not found. Install Android Platform Tools or put adb in ~/Downloads/platform-tools/adb."
        case .noDeviceConnected:
            return "No Android device connected. Plug in via USB and enable USB debugging."
        case .deviceUnauthorized(let serial):
            return "Device \(serial) is unauthorized. Unlock your phone and accept the USB debugging prompt."
        case .deviceOffline(let serial):
            return "Device \(serial) is offline. Replug the USB cable and try again."
        case .commandFailed(let detail):
            return detail.isEmpty ? "adb command failed." : detail
        case .cancelled:
            return "Cancelled."
        }
    }
}

struct ProcessResult {
    let exitCode: Int32
    let stdout: String
    let stderr: String
}

final class ProcessTracker {
    private let lock = NSLock()
    private var active: [Process] = []
    private var cancelledFlag = false

    var isCancelled: Bool {
        lock.lock()
        defer { lock.unlock() }
        return cancelledFlag
    }

    func reset() {
        lock.lock()
        cancelledFlag = false
        active.removeAll()
        lock.unlock()
    }

    func register(_ proc: Process) -> Bool {
        lock.lock()
        defer { lock.unlock() }
        if cancelledFlag {
            return false
        }
        active.append(proc)
        return true
    }

    func unregister(_ proc: Process) {
        lock.lock()
        active.removeAll { $0 === proc }
        lock.unlock()
    }

    func cancelAll() {
        lock.lock()
        cancelledFlag = true
        let procs = active
        lock.unlock()
        for p in procs where p.isRunning {
            p.terminate()
        }
    }
}

final class AdbClient {
    static func findAdbPath() -> String? {
        let fm = FileManager.default
        let home = fm.homeDirectoryForCurrentUser.path

        var candidates: [String] = []
        if let envPath = ProcessInfo.processInfo.environment["PATH"] {
            for dir in envPath.split(separator: ":") {
                candidates.append(String(dir) + "/adb")
            }
        }
        candidates.append(contentsOf: [
            "\(home)/Downloads/platform-tools/adb",
            "\(home)/Library/Android/sdk/platform-tools/adb",
            "/opt/homebrew/bin/adb",
            "/usr/local/bin/adb",
            "\(home)/bin/adb"
        ])

        for path in candidates {
            if fm.isExecutableFile(atPath: path) {
                return path
            }
        }
        return nil
    }

    static func runProcess(
        executable: String,
        arguments: [String],
        tracker: ProcessTracker? = nil
    ) throws -> ProcessResult {
        if tracker?.isCancelled == true {
            throw AdbError.cancelled
        }

        let proc = Process()
        proc.executableURL = URL(fileURLWithPath: executable)
        proc.arguments = arguments

        let outPipe = Pipe()
        let errPipe = Pipe()
        proc.standardOutput = outPipe
        proc.standardError = errPipe

        if let tracker = tracker, !tracker.register(proc) {
            throw AdbError.cancelled
        }
        defer { tracker?.unregister(proc) }

        var outData = Data()
        var errData = Data()
        let group = DispatchGroup()

        group.enter()
        DispatchQueue.global(qos: .utility).async {
            outData = outPipe.fileHandleForReading.readDataToEndOfFile()
            group.leave()
        }

        group.enter()
        DispatchQueue.global(qos: .utility).async {
            errData = errPipe.fileHandleForReading.readDataToEndOfFile()
            group.leave()
        }

        try proc.run()
        proc.waitUntilExit()
        group.wait()

        if tracker?.isCancelled == true {
            throw AdbError.cancelled
        }

        let stdout = String(data: outData, encoding: .utf8) ?? ""
        let stderr = String(data: errData, encoding: .utf8) ?? ""
        return ProcessResult(exitCode: proc.terminationStatus, stdout: stdout, stderr: stderr)
    }

    static func listDevices(adbPath: String) throws -> [AdbDevice] {
        let res = try runProcess(executable: adbPath, arguments: ["devices", "-l"])
        if res.exitCode != 0 {
            throw AdbError.commandFailed(res.stderr.trimmingCharacters(in: .whitespacesAndNewlines))
        }
        return CoreLogic.parseAdbDevices(res.stdout)
    }

    static func listRemoteEntries(
        adbPath: String,
        serial: String,
        remotePath: String,
        includeHidden: Bool = false
    ) throws -> [RemoteEntry] {
        let quoted = CoreLogic.shellQuote(remotePath)
        let cmd = "cd \(quoted) && find . -mindepth 1 -maxdepth 1 -exec stat -L -c \"%F\t%s\t%n\" {} + 2>/dev/null"
        let res = try runProcess(executable: adbPath, arguments: ["-s", serial, "shell", cmd])
        if res.exitCode != 0 && res.stdout.isEmpty {
            let msg = res.stderr.trimmingCharacters(in: .whitespacesAndNewlines)
            throw AdbError.commandFailed(msg.isEmpty ? "Cannot read \(remotePath)" : msg)
        }
        return CoreLogic.parseRemoteEntries(res.stdout, includeHidden: includeHidden)
    }

    static func remotePathKind(adbPath: String, serial: String, remotePath: String) throws -> RemotePathKind {
        let quoted = CoreLogic.shellQuote(remotePath)
        let cmd = "if [ -d \(quoted) ]; then echo DIR; elif [ -f \(quoted) ]; then echo \"FILE $(stat -L -c '%s' \(quoted))\"; else echo NONE; fi"
        let res = try runProcess(executable: adbPath, arguments: ["-s", serial, "shell", cmd])
        return CoreLogic.parseRemotePathKind(res.stdout)
    }

    static func fetchRemoteInventory(
        adbPath: String,
        serial: String,
        originPath: String,
        tracker: ProcessTracker
    ) throws -> (files: [RemoteFile], directories: [String]) {
        let quoted = CoreLogic.shellQuote(originPath)

        let filesCmd = "cd \(quoted) && find . -type f -exec stat -c '%s %n' {} +"
        let filesRes = try runProcess(executable: adbPath, arguments: ["-s", serial, "shell", filesCmd], tracker: tracker)
        if filesRes.exitCode != 0 && filesRes.stdout.isEmpty {
            let err = filesRes.stderr.trimmingCharacters(in: .whitespacesAndNewlines)
            if !err.isEmpty {
                throw AdbError.commandFailed("Failed to list source files: \(err)")
            }
        }

        let dirsCmd = "cd \(quoted) && find . -mindepth 1 -type d"
        let dirsRes = try runProcess(executable: adbPath, arguments: ["-s", serial, "shell", dirsCmd], tracker: tracker)
        if dirsRes.exitCode != 0 && dirsRes.stdout.isEmpty {
            let err = dirsRes.stderr.trimmingCharacters(in: .whitespacesAndNewlines)
            if !err.isEmpty {
                throw AdbError.commandFailed("Failed to list source directories: \(err)")
            }
        }

        let files = CoreLogic.parseRemoteFiles(filesRes.stdout)
        let dirs = CoreLogic.parseRemoteDirectories(dirsRes.stdout)
        return (files, dirs)
    }
}
