import SwiftUI
import Capacitor

@main
struct CapacitorApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) var appDelegate
    @StateObject private var launchCover = LaunchCover.shared

    var body: some Scene {
        WindowGroup {
            ZStack {
                // Behind the status bar: the page colour (#F7F7F7, Paper), the same
                // as the top bar of the web app.
                Color(red: 247 / 255, green: 247 / 255, blue: 247 / 255)
                    .ignoresSafeArea()
                // The page starts under the status bar, as in the web app on
                // the Home Screen ("default" status bar). At the bottom it
                // goes to the edge, and the page keeps its own space for the
                // home bar (env(safe-area-inset-bottom) in the CSS).
                CapacitorView()
                    .ignoresSafeArea(edges: .bottom)
                // The start picture stays until the first page has loaded
                // (LaunchCover). It is the picture of the launch screen, at
                // the same place, so the change is not seen.
                if launchCover.shown {
                    // In an overlay of a colour that fills the screen, so the
                    // big picture does not make the ZStack bigger.
                    Color(red: 247 / 255, green: 247 / 255, blue: 247 / 255)
                        .overlay(Image("Splash").resizable().scaledToFill())
                        .clipped()
                        .ignoresSafeArea()
                        .accessibilityHidden(true)
                        .transition(.opacity)
                }
            }
            .onOpenURL { url in
                SceneDelegateProxy.shared.handle(openURL: url)
            }
            .onContinueUserActivity(NSUserActivityTypeBrowsingWeb) { activity in
                SceneDelegateProxy.shared.handle(userActivity: activity)
            }
        }
    }
}

/// The start picture over the web view, until the first page shows.
///
/// iOS takes the launch screen away as soon as the app's window shows. The
/// first page then needs a second or two on 4G, and an empty grey screen
/// looks as if the app is broken. So the same picture stays until the
/// first page has loaded (`WebViewGuard`), or the "No signal" page shows,
/// and for `longest` seconds at most (`CgateBridgeViewController`).
@MainActor
final class LaunchCover: ObservableObject {
    static let shared = LaunchCover()

    /// The most time that the picture stays, in seconds.
    static let longest: TimeInterval = 8

    @Published private(set) var shown = true

    func hide() {
        guard shown else { return }
        withAnimation(.easeOut(duration: 0.25)) {
            shown = false
        }
    }
}
