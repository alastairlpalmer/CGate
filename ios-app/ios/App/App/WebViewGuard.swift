import Capacitor
import UIKit
import WebKit

/// Sits in front of Capacitor's delegates of the web view (navigation and
/// UI). It answers four calls itself, and passes each one on to Capacitor
/// where Capacitor must see it. Every other call goes straight to Capacitor
/// (`forwardingTarget(for:)`).
///
/// Two jobs (docs/TESTFLIGHT_PLAN.md, section 4.2):
///
/// 1. **No signal (item N3).** A page that the person opens (GET) and that
///    cannot load because the phone has no connection: the app's own
///    "No signal" page shows (www/no-signal.html). Its button opens the
///    same page again, and it opens by itself when the signal comes back.
///    A form that the person sends (POST) and that cannot go: the page
///    stays, with what the person typed, and a message says that nothing
///    was saved.
///
///    Capacitor has a setting for this (`server.errorPath`), but it shows
///    its page for every failure, also when a load is only stopped (for
///    example a second tap on a link). So the app does not use that
///    setting.
///
/// 2. **Links that open a new tab (item N6).** Capacitor sends every one to
///    Safari. Safari does not have the app's sign-in, so a page of the web
///    app (an invoice PDF, a document) would show the sign-in page there.
///    So a new-tab link to a page of the web app opens in the app. A swipe
///    from the left edge comes back. A link to another site still opens in
///    Safari.
final class WebViewGuard: NSObject, WKNavigationDelegate, WKUIDelegate {
    /// Capacitor's delegate (navigation and UI). The web view holds its
    /// delegates weakly, and Capacitor's bridge holds this one, so this
    /// strong reference makes no loop. It never changes, and the compiler
    /// knows that the type is safe to read from any thread, so the two
    /// forwarding methods below can read it.
    private let capacitor: WebViewDelegationHandler
    /// The address of the web app, for example https://c-gate.app/?source=app.
    private let home: URL
    /// The local page, capacitor://localhost/no-signal.html.
    private let noSignalPage: URL
    /// Whether the last main-frame navigation was a GET.
    private var lastWasGet = true

    /// The errors that mean "no connection". Others (a stopped load, a bad
    /// page) are not shown as "No signal".
    private static let noConnection: Set<URLError.Code> = [
        .notConnectedToInternet,
        .networkConnectionLost,
        .timedOut,
        .cannotFindHost,
        .cannotConnectToHost,
        .dnsLookupFailed,
        .internationalRoamingOff,
        .dataNotAllowed,
        .callIsActive,
        .secureConnectionFailed,
        .cannotLoadFromNetwork
    ]

    init(wrapping capacitor: WebViewDelegationHandler, home: URL, noSignalPage: URL) {
        self.capacitor = capacitor
        self.home = home
        self.noSignalPage = noSignalPage
        super.init()
    }

    // MARK: - Pass the other calls to Capacitor

    // NSObject's methods: not tied to the main thread, as in NSObject.
    nonisolated override func responds(to aSelector: Selector!) -> Bool {
        return super.responds(to: aSelector) || capacitor.responds(to: aSelector)
    }

    nonisolated override func forwardingTarget(for aSelector: Selector!) -> Any? {
        if !super.responds(to: aSelector), capacitor.responds(to: aSelector) {
            return capacitor
        }
        return super.forwardingTarget(for: aSelector)
    }

    // MARK: - Navigation

    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        if navigationAction.targetFrame?.isMainFrame ?? true {
            lastWasGet = isGet(navigationAction.request)
        }
        capacitor.webView(webView, decidePolicyFor: navigationAction, decisionHandler: decisionHandler)
    }

    // The force unwrap is part of the protocol declaration.
    // swiftlint:disable:next implicitly_unwrapped_optional
    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        capacitor.webView(webView, didFailProvisionalNavigation: navigation, withError: error)
        showNoSignal(for: error, in: webView)
    }

    // swiftlint:disable:next implicitly_unwrapped_optional
    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        capacitor.webView(webView, didFail: navigation, withError: error)
        showNoSignal(for: error, in: webView)
    }

    // MARK: - New tabs

    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration, for navigationAction: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        let request = navigationAction.request
        if let url = request.url, isOurs(url), isGet(request) {
            webView.load(request)
            return nil
        }
        return capacitor.webView(webView, createWebViewWith: configuration, for: navigationAction, windowFeatures: windowFeatures)
    }

    // MARK: - No signal

    private func showNoSignal(for error: Error, in webView: WKWebView) {
        let error = error as NSError
        guard error.domain == NSURLErrorDomain,
              Self.noConnection.contains(URLError.Code(rawValue: error.code)) else {
            return
        }
        let failed = error.userInfo[NSURLErrorFailingURLErrorKey] as? URL
        let current = webView.url
        if !lastWasGet, let current = current, isOurs(current) {
            // A form that did not go. Keep the page: the person's typing is on it.
            showNotSent(over: webView)
            return
        }
        let target: URL
        if lastWasGet, let failed = failed, isOurs(failed) {
            target = failed
        } else if let current = current, isOurs(current) {
            target = current
        } else {
            target = home
        }
        var address = URLComponents(url: noSignalPage, resolvingAgainstBaseURL: false)
        address?.queryItems = [URLQueryItem(name: "to", value: target.absoluteString)]
        if let url = address?.url {
            webView.load(URLRequest(url: url))
        }
    }

    private func showNotSent(over webView: WKWebView) {
        guard let screen = webView.window?.rootViewController else { return }
        var top = screen
        while let shown = top.presentedViewController {
            top = shown
        }
        guard !(top is UIAlertController) else { return }
        let alert = UIAlertController(
            title: "No signal",
            message: "EquiTab could not send this. Nothing is saved. Your changes are still on the page. Try again when you have a signal.",
            preferredStyle: .alert
        )
        alert.addAction(UIAlertAction(title: "OK", style: .default))
        top.present(alert, animated: true)
    }

    // MARK: - Helpers

    /// A page of the web app: the same scheme, host and port as `home`.
    static func isPage(_ url: URL, of home: URL) -> Bool {
        return url.scheme?.lowercased() == home.scheme?.lowercased()
            && url.host?.lowercased() == home.host?.lowercased()
            && url.port == home.port
            && url.user == nil
            && url.password == nil
    }

    private func isOurs(_ url: URL) -> Bool {
        return Self.isPage(url, of: home)
    }

    private func isGet(_ request: URLRequest) -> Bool {
        return (request.httpMethod ?? "GET").uppercased() == "GET"
    }
}
