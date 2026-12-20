import Capacitor
import UIKit
import WebKit

/// The app's one screen: Capacitor's web view, with seven additions
/// (docs/TESTFLIGHT_PLAN.md, section 4.3; docs/TESTFLIGHT_READINESS_REVIEW.md).
///
/// 1. `CgateApp/<version>` at the end of the user agent, so the web app
///    knows that it runs in the app (item N4). It shows or hides parts of
///    a page only. It is not a security check.
/// 2. The Google sign-in sheet (`CgateAuthPlugin`, item N1). A plugin in the
///    app itself is registered here, not found by `npx cap sync`.
/// 3. `WebViewGuard`: the "No signal" page (item N3), and a new-tab link to
///    a page of the web app opens in the app, not in Safari (item N6).
/// 4. A swipe from the left edge goes back one page, as in Safari.
/// 5. A link to the web app that the person taps outside the app, for
///    example in an email, opens its page here (item N10, `openLink`).
/// 6. No link preview on a long press: its "Open in Safari" goes to Safari,
///    which does not have the app's sign-in (review item R5).
/// 7. The start picture stays until the first page has loaded
///    (`LaunchCover` in App.swift, review item R2). `WebViewGuard` takes it
///    away; this is the limit if no page loads.
final class CgateBridgeViewController: CAPBridgeViewController {
    /// The web view holds its delegates weakly, so this holds the guard.
    private var guardian: WebViewGuard?

    override func webViewConfiguration(for instanceConfiguration: InstanceConfiguration) -> WKWebViewConfiguration {
        let configuration = super.webViewConfiguration(for: instanceConfiguration)
        let version = Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "0"
        let mark = "CgateApp/\(version)"
        if let name = configuration.applicationNameForUserAgent, !name.isEmpty {
            configuration.applicationNameForUserAgent = "\(name) \(mark)"
        } else {
            configuration.applicationNameForUserAgent = mark
        }
        return configuration
    }

    override func capacitorDidLoad() {
        super.capacitorDidLoad()
        bridge?.registerPluginInstance(CgateAuthPlugin())

        DispatchQueue.main.asyncAfter(deadline: .now() + LaunchCover.longest) {
            LaunchCover.shared.hide()
        }

        guard let webView = webView, let bridge = bridge else { return }
        webView.allowsBackForwardNavigationGestures = true
        webView.allowsLinkPreview = false
        // Capacitor's one handler is both delegates (CAPBridgeViewController).
        if let capacitor = webView.navigationDelegate as? WebViewDelegationHandler,
           webView.uiDelegate === capacitor {
            let guardian = WebViewGuard(
                wrapping: capacitor,
                home: bridge.config.appStartServerURL,
                noSignalPage: bridge.config.localURL.appendingPathComponent("no-signal.html")
            )
            self.guardian = guardian
            webView.navigationDelegate = guardian
            webView.uiDelegate = guardian
        }

        // Before the screen shows: Capacitor keeps a link that started the
        // app until then (SceneDelegateProxy).
        NotificationCenter.default.addObserver(
            self,
            selector: #selector(openLink(_:)),
            name: .capacitorSceneOpenUniversalLink,
            object: nil
        )
    }

    /// A link that iOS gives to the app (a "universal link", item N10).
    /// iOS does this for a site that names the app
    /// (/.well-known/apple-app-site-association, core/views/well_known.py)
    /// and that the app names (App.entitlements, "applinks:"). The page
    /// opens here, with the app's sign-in. A link to another address (a
    /// staging build and a link to the live site) changes nothing: the app
    /// stays on its page.
    @objc private func openLink(_ notification: Notification) {
        guard let url = notification.userInfo?["url"] as? URL,
              let webView = webView,
              let home = bridge?.config.appStartServerURL,
              WebViewGuard.isPage(url, of: home) else {
            return
        }
        webView.load(URLRequest(url: url))
    }
}
