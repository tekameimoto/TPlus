import SwiftUI
import AppKit

@main
struct TPlusLocoLauncherApp: App {
    var body: some Scene {
        WindowGroup { SplashView().frame(width: 720, height: 440).preferredColorScheme(.dark) }
            .windowStyle(.hiddenTitleBar)
            .windowResizability(.contentSize)
    }
}

struct SplashView: View {
    @State private var reveal = false
    @State private var pulse = false
    @State private var launched = false

    var body: some View {
        ZStack {
            Color(red: 0.018, green: 0.012, blue: 0.016)
            RadialGradient(colors: [Color(red: 0.42, green: 0.015, blue: 0.035).opacity(pulse ? 0.48 : 0.20), .clear],
                           center: .center, startRadius: 30, endRadius: 390)
            VStack(spacing: 18) {
                ZStack {
                    Circle().fill(Color.red.opacity(pulse ? 0.16 : 0.06)).frame(width: 250, height: 250).blur(radius: 34)
                    HornMark().stroke(Color(red: 0.92, green: 0.035, blue: 0.075),
                                      style: StrokeStyle(lineWidth: 7, lineCap: .round, lineJoin: .round))
                        .frame(width: 210, height: 150).opacity(reveal ? 1 : 0)
                        .shadow(color: .red.opacity(0.95), radius: pulse ? 24 : 10).offset(y: -48)
                    Text("T+").font(.system(size: 112, weight: .black, design: .rounded)).tracking(-9)
                        .foregroundStyle(.white).shadow(color: .red.opacity(pulse ? 0.95 : 0.45), radius: pulse ? 28 : 10)
                        .scaleEffect(reveal ? 1 : 0.78).opacity(reveal ? 1 : 0)
                    Text("LOCO").font(.system(size: 18, weight: .black, design: .monospaced)).tracking(9)
                        .foregroundStyle(Color(red: 1, green: 0.12, blue: 0.18)).offset(y: 93).opacity(reveal ? 1 : 0)
                }.frame(height: 245)
                Text("LOCATION INTELLIGENCE").font(.system(size: 12, weight: .semibold, design: .monospaced))
                    .tracking(4).foregroundStyle(Color.white.opacity(0.48))
                Button(action: launchEngine) {
                    HStack(spacing: 10) {
                        Image(systemName: "bolt.fill")
                        Text(launched ? "LAUNCHING LOCO" : "ENTER").tracking(3)
                    }.font(.system(size: 12, weight: .bold, design: .monospaced)).foregroundStyle(.white)
                     .padding(.horizontal, 30).padding(.vertical, 13)
                     .background(Color(red: 0.48, green: 0.015, blue: 0.045))
                     .overlay(RoundedRectangle(cornerRadius: 5).stroke(.red.opacity(0.8), lineWidth: 1))
                     .shadow(color: .red.opacity(0.35), radius: 14)
                }.buttonStyle(.plain).disabled(launched)
                Button("SKIP INTRO") { launchEngine() }
                    .font(.system(size: 10, weight: .medium, design: .monospaced)).tracking(2)
                    .foregroundStyle(.white.opacity(0.38)).padding(.top, 2).disabled(launched)
            }
        }
        .onAppear {
            withAnimation(.easeOut(duration: 1.0)) { reveal = true }
            withAnimation(.easeInOut(duration: 1.8).repeatForever(autoreverses: true)) { pulse = true }
            DispatchQueue.main.asyncAfter(deadline: .now() + 2.6) { if !launched { launchEngine() } }
        }
    }

    private func launchEngine() {
        guard !launched else { return }
        guard let resources = Bundle.main.resourceURL else {
            showError("The T+ Loco app bundle has no Resources directory.")
            return
        }
        let engine = resources.appendingPathComponent("TPlusLocoEngine", isDirectory: true)
        let script = engine.appendingPathComponent("test_super.py")
        let python = engine.appendingPathComponent("venv/bin/python")
        guard FileManager.default.isExecutableFile(atPath: python.path),
              FileManager.default.fileExists(atPath: script.path) else {
            showError("The packaged Python runtime or engine entry point is missing. Rebuild after running the engine setup.")
            return
        }
        do {
            let support = FileManager.default.homeDirectoryForCurrentUser
                .appendingPathComponent("Library/Application Support/T+ Loco", isDirectory: true)
            try FileManager.default.createDirectory(at: support, withIntermediateDirectories: true)
            var environment = ProcessInfo.processInfo.environment
            environment["TPLUS_LOCO_DATA_DIR"] = support.path
            environment["PYTHONUNBUFFERED"] = "1"

            let logURL = support.appendingPathComponent("loco.log")
            // Keep diagnostics bounded so repeated failed launches cannot fill the disk.
            if let attributes = try? FileManager.default.attributesOfItem(atPath: logURL.path),
               let size = attributes[.size] as? NSNumber,
               size.int64Value > 10 * 1024 * 1024 {
                let previousLog = support.appendingPathComponent("loco.log.1")
                try? FileManager.default.removeItem(at: previousLog)
                try FileManager.default.moveItem(at: logURL, to: previousLog)
            }
            if !FileManager.default.fileExists(atPath: logURL.path) {
                guard FileManager.default.createFile(atPath: logURL.path, contents: nil) else {
                    throw NSError(domain: "TPlusLoco", code: 1,
                                  userInfo: [NSLocalizedDescriptionKey: "Could not create the T+ Loco log file."])
                }
            }
            let logHandle = try FileHandle(forWritingTo: logURL)
            try logHandle.seekToEnd()

            let task = Process()
            task.executableURL = python
            task.arguments = [script.path]
            task.currentDirectoryURL = engine
            task.environment = environment
            task.standardOutput = logHandle
            task.standardError = logHandle
            try task.run()
            launched = true
            NSApp.terminate(nil)
        } catch {
            showError("T+ Loco could not start:\n\(error.localizedDescription)")
        }
    }

    private func showError(_ message: String) {
        let alert = NSAlert()
        alert.messageText = "T+ Loco could not start"
        alert.informativeText = message
        alert.alertStyle = .critical
        alert.runModal()
    }
}

struct HornMark: Shape {
    func path(in rect: CGRect) -> Path {
        var p = Path()
        p.move(to: CGPoint(x: rect.width * 0.28, y: rect.height * 0.72))
        p.addCurve(to: CGPoint(x: rect.width * 0.04, y: rect.height * 0.02),
                   control1: CGPoint(x: rect.width * 0.08, y: rect.height * 0.55),
                   control2: CGPoint(x: rect.width * 0.02, y: rect.height * 0.24))
        p.addCurve(to: CGPoint(x: rect.width * 0.43, y: rect.height * 0.60),
                   control1: CGPoint(x: rect.width * 0.10, y: rect.height * 0.34),
                   control2: CGPoint(x: rect.width * 0.25, y: rect.height * 0.49))
        p.move(to: CGPoint(x: rect.width * 0.72, y: rect.height * 0.72))
        p.addCurve(to: CGPoint(x: rect.width * 0.96, y: rect.height * 0.02),
                   control1: CGPoint(x: rect.width * 0.92, y: rect.height * 0.55),
                   control2: CGPoint(x: rect.width * 0.98, y: rect.height * 0.24))
        p.addCurve(to: CGPoint(x: rect.width * 0.57, y: rect.height * 0.60),
                   control1: CGPoint(x: rect.width * 0.90, y: rect.height * 0.34),
                   control2: CGPoint(x: rect.width * 0.75, y: rect.height * 0.49))
        return p
    }
}
