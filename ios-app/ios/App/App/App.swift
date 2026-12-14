import SwiftUI
import Capacitor

@main
struct CapacitorApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) var appDelegate

    var body: some Scene {
        WindowGroup {
            ZStack {
                // Behind the status bar: the page colour (#F5F2EA), the same
                // as the top bar of the web app.
                Color(red: 245 / 255, green: 242 / 255, blue: 234 / 255)
                    .ignoresSafeArea()
                // The page starts under the status bar, as in the web app on
                // the Home Screen ("default" status bar). At the bottom it
                // goes to the edge, and the page keeps its own space for the
                // home bar (env(safe-area-inset-bottom) in the CSS).
                CapacitorView()
                    .ignoresSafeArea(edges: .bottom)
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
