import SwiftUI
import AppKit

@main
struct EVILNetryxLauncherApp: App {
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
                    Text("EVIL").font(.system(size: 18, weight: .black, design: .monospaced)).tracking(9)
                        .foregroundStyle(Color(red: 1, green: 0.12, blue: 0.18)).offset(y: 93).opacity(reveal ? 1 : 0)
                }.frame(height: 245)
                Text("NETRYX ASTRA V2").font(.system(size: 12, weight: .semibold, design: .monospaced))
                    .tracking(4).foregroundStyle(Color.white.opacity(0.48))
                Button(action: launchEngine) {
                    HStack(spacing: 10) {
                        Image(systemName: "bolt.fill")
                        Text(launched ? "LAUNCHING NETRYX" : "ENTER").tracking(3)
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
        launched = true
        do {
            let engine = Bundle.main.resourceURL!.appendingPathComponent("NetryxEngine", isDirectory: true)
            let script = engine.appendingPathComponent("test_super.py")
            let python = engine.appendingPathComponent("venv/bin/python")
            let task = Process()
            if FileManager.default.isExecutableFile(atPath: python.path) {
                task.executableURL = python; task.arguments = [script.path]
            } else {
                task.executableURL = URL(fileURLWithPath: "/usr/bin/env"); task.arguments = ["python3", script.path]
            }
            task.currentDirectoryURL = engine
            task.standardOutput = FileHandle.standardOutput
            task.standardError = FileHandle.standardError
            try task.run()
            NSApp.terminate(nil)
        } catch {
            launched = false
            let alert = NSAlert()
            alert.messageText = "Netryx could not start"
            alert.informativeText = "Check the bundled NetryxEngine folder and Python environment.\n\n\(error.localizedDescription)"
            alert.alertStyle = .critical
            alert.runModal()
        }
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
