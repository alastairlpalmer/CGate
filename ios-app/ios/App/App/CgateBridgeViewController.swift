import Capacitor
import UIKit
import WebKit

/// The app's one screen: Capacitor's web view, with four additions
/// (docs/TESTFLIGHT_PLAN.md, section 4.3).
///
/// 1. `CgateApp/<version>` at the end of the user agent, so the web app
///    knows that it runs in the app (item N4). It shows or hides parts of
///    a page only. It is not a security check.
/// 2. The Google sign-in sheet (`CgateAuthPlugin`, item N1). A plugin in the
///    app itself is registered here, not found by `npx cap sync`.
/// 3. `WebViewGuard`: the "No signal" page (item N3), and a new-tab link to
///    a page of the web app opens in the app, not in Safari (item N6).
/// 4. A swipe from the left edge goes back one page, as in Safari.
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

        guard let webView = webView, let bridge = bridge else { return }
        webView.allowsBackForwardNavigationGestures = true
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
    }
}
