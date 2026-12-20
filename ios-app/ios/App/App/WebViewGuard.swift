import Capacitor
import UIKit
import WebKit

/// Sits in front of Capacitor's delegates of the web view (navigation and
/// UI). It answers some calls itself, and passes each one on to Capacitor
/// where Capacitor must see it. Every other call goes straight to Capacitor
/// (`forwardingTarget(for:)`).
///
/// Four jobs (docs/TESTFLIGHT_PLAN.md, section 4.2, and
/// docs/TESTFLIGHT_READINESS_REVIEW.md):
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
///
/// 3. **Files (item N5, review item R1).** Capacitor does not handle a
///    download. A file that the web app sends to be saved (a CSV, a ZIP:
///    `Content-Disposition: attachment`), or that the web view cannot
///    show, would show as raw text or do nothing. So the app saves it and
///    opens the share sheet (Save to Files, Mail, AirDrop). The page stays
///    where it was. A PDF that the web app shows in place still opens in
///    the app.
///
/// 4. **The start picture (review item R2).** It goes when the first page
///    has loaded (`LaunchCover` in App.swift).
final class WebViewGuard: NSObject, WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate {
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
    /// The file of each download that is on its way.
    private var downloads: [ObjectIdentifier: URL] = [:]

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
        // A link with the "download" attribute, on a page of the web app.
        if navigationAction.shouldPerformDownload, let url = navigationAction.request.url,
           isOurs(url) || url.scheme?.lowercased() == "blob" {
            decisionHandler(.download)
            return
        }
        if navigationAction.targetFrame?.isMainFrame ?? true {
            lastWasGet = isGet(navigationAction.request)
        }
        capacitor.webView(webView, decidePolicyFor: navigationAction, decisionHandler: decisionHandler)
    }

    // Capacitor does not answer this call, so nothing is passed on.
    func webView(_ webView: WKWebView, decidePolicyFor navigationResponse: WKNavigationResponse, decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        decisionHandler(isFile(navigationResponse) ? .download : .allow)
    }

    // swiftlint:disable:next implicitly_unwrapped_optional
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        capacitor.webView(webView, didFinish: navigation)
        LaunchCover.shared.hide()
    }

    // The force unwrap is part of the protocol declaration.
    // swiftlint:disable:next implicitly_unwrapped_optional
    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        capacitor.webView(webView, didFailProvisionalNavigation: navigation, withError: error)
        afterFailure(error, in: webView)
    }

    // swiftlint:disable:next implicitly_unwrapped_optional
    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        capacitor.webView(webView, didFail: navigation, withError: error)
        afterFailure(error, in: webView)
    }

    /// The "No signal" page, or the start picture goes: no page will load.
    /// A stopped load (another page took its place) changes nothing.
    private func afterFailure(_ error: Error, in webView: WKWebView) {
        if showNoSignal(for: error, in: webView) { return }
        let error = error as NSError
        if error.domain == NSURLErrorDomain, error.code == NSURLErrorCancelled { return }
        LaunchCover.shared.hide()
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

    /// True when the error means "no connection": the page or the message
    /// shows.
    @discardableResult
    private func showNoSignal(for error: Error, in webView: WKWebView) -> Bool {
        let error = error as NSError
        guard error.domain == NSURLErrorDomain,
              Self.noConnection.contains(URLError.Code(rawValue: error.code)) else {
            return false
        }
        let failed = error.userInfo[NSURLErrorFailingURLErrorKey] as? URL
        let current = webView.url
        if !lastWasGet, let current = current, isOurs(current) {
            // A form that did not go. Keep the page: the person's typing is on it.
            LaunchCover.shared.hide()
            showNotSent(over: webView)
            return true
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
        return true
    }

    private func showNotSent(over webView: WKWebView) {
        showAlert(
            title: "No signal",
            message: "EquiTab could not send this. Nothing is saved. Your changes are still on the page. Try again when you have a signal.",
            over: webView
        )
    }

    private func showAlert(title: String, message: String, over webView: WKWebView) {
        guard let top = topScreen(of: webView), !(top is UIAlertController) else { return }
        let alert = UIAlertController(title: title, message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "OK", style: .default))
        top.present(alert, animated: true)
    }

    /// The screen on top: a sheet or a message shows over it.
    private func topScreen(of webView: WKWebView) -> UIViewController? {
        guard let screen = webView.window?.rootViewController else { return nil }
        var top = screen
        while let shown = top.presentedViewController {
            top = shown
        }
        return top
    }

    // MARK: - Files

    /// A file to save, not a page to show: the web app's own answer, in the
    /// main frame, sent as an attachment or of a type that the web view
    /// cannot show. A page that has not loaded (an error) is shown.
    private func isFile(_ navigationResponse: WKNavigationResponse) -> Bool {
        guard navigationResponse.isForMainFrame,
              let response = navigationResponse.response as? HTTPURLResponse,
              (200..<300).contains(response.statusCode),
              let url = response.url, isOurs(url) else {
            return false
        }
        let disposition = (response.value(forHTTPHeaderField: "Content-Disposition") ?? "")
            .trimmingCharacters(in: .whitespaces).lowercased()
        return disposition.hasPrefix("attachment") || !navigationResponse.canShowMIMEType
    }

    func webView(_ webView: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload) {
        download.delegate = self
    }

    func webView(_ webView: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) {
        download.delegate = self
    }

    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse, suggestedFilename: String, completionHandler: @escaping (URL?) -> Void) {
        // A folder of its own for each file, so the file keeps its name
        // (the share sheet and Files show it) and two files never meet.
        let folder = FileManager.default.temporaryDirectory
            .appendingPathComponent("Downloads", isDirectory: true)
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        do {
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        } catch {
            completionHandler(nil)
            return
        }
        let file = folder.appendingPathComponent(Self.fileName(suggestedFilename))
        downloads[ObjectIdentifier(download)] = file
        completionHandler(file)
    }

    func downloadDidFinish(_ download: WKDownload) {
        guard let file = downloads.removeValue(forKey: ObjectIdentifier(download)) else { return }
        guard let webView = download.webView, let top = topScreen(of: webView) else {
            try? FileManager.default.removeItem(at: file.deletingLastPathComponent())
            return
        }
        let sheet = UIActivityViewController(activityItems: [file], applicationActivities: nil)
        // Only an iPad needs a place for the sheet; the app is for iPhone,
        // but iOS runs it on an iPad too.
        sheet.popoverPresentationController?.sourceView = webView
        sheet.popoverPresentationController?.sourceRect = CGRect(x: webView.bounds.midX, y: webView.bounds.midY, width: 1, height: 1)
        sheet.completionWithItemsHandler = { _, _, _, _ in
            // Files and Mail have made their own copy by now.
            try? FileManager.default.removeItem(at: file.deletingLastPathComponent())
        }
        top.present(sheet, animated: true)
    }

    func download(_ download: WKDownload, didFailWithError error: Error, resumeData: Data?) {
        if let file = downloads.removeValue(forKey: ObjectIdentifier(download)) {
            try? FileManager.default.removeItem(at: file.deletingLastPathComponent())
        }
        guard let webView = download.webView else { return }
        showAlert(
            title: "The file did not download",
            message: "Try again. If you have no signal, try again when you have a signal.",
            over: webView
        )
    }

    /// The name that the server gave, made safe for a file: no folder part.
    static func fileName(_ suggested: String) -> String {
        let name = suggested
            .components(separatedBy: CharacterSet(charactersIn: "/\\:"))
            .joined(separator: "-")
            .trimmingCharacters(in: CharacterSet(charactersIn: " ."))
        return name.isEmpty ? "EquiTab download" : name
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
