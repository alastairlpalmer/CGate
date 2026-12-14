import AuthenticationServices
import Capacitor
import UIKit

/// The Google sign-in sheet (docs/TESTFLIGHT_PLAN.md, item N1).
///
/// Google does not allow its sign-in page in an app's web view. So the
/// sign-in page (horse_management/static/js/google_app.js) asks this
/// plugin to open the sign-in in the system sheet. The server sends the
/// sheet to `app.cgate.yard://google-sign-in?...` at the end. The plugin
/// gives that address back to the page, and the page finishes the
/// sign-in in the app.
///
/// From the page:
///
///     Capacitor.Plugins.CgateAuth.signIn({ url, callbackScheme }) -> Promise<{ url }>
///
/// It rejects with the code `cancelled` when the person closes the sheet,
/// and with another code for every other failure.
@objc(CgateAuthPlugin)
final class CgateAuthPlugin: CAPPlugin, CAPBridgedPlugin {
    let identifier = "CgateAuthPlugin"
    let jsName = "CgateAuth"
    let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "signIn", returnType: CAPPluginReturnPromise)
    ]

    /// The open sheet. Only used on the main thread. The sheet closes if
    /// nothing holds it.
    private var session: ASWebAuthenticationSession?

    @objc func signIn(_ call: CAPPluginCall) {
        // Open only the app's own address: the sheet shares Safari's
        // cookies, so it must not open a page that another site chose.
        guard let address = call.getString("url"),
              let url = URL(string: address),
              url.scheme?.lowercased() == "https",
              let host = url.host?.lowercased(),
              host == bridge?.config.serverURL.host?.lowercased() else {
            call.reject("The sign-in address is not the address of the app.", "refused")
            return
        }
        // The sheet closes only for the app's own scheme, which is the
        // bundle ID (app.cgate.yard).
        let scheme = Bundle.main.bundleIdentifier ?? ""
        guard !scheme.isEmpty, call.getString("callbackScheme") == scheme else {
            call.reject("The return address is not the address of the app.", "refused")
            return
        }

        DispatchQueue.main.async {
            guard self.session == nil else {
                call.reject("A sign-in sheet is already open.", "busy")
                return
            }
            let finish: (URL?, Error?) -> Void = { callbackURL, error in
                DispatchQueue.main.async {
                    self.session = nil
                    if let callbackURL = callbackURL {
                        call.resolve(["url": callbackURL.absoluteString])
                    } else if let error = error as? ASWebAuthenticationSessionError, error.code == .canceledLogin {
                        call.reject("The person closed the sign-in sheet.", "cancelled")
                    } else {
                        call.reject("The sign-in sheet did not finish.", "failed", error)
                    }
                }
            }
            let session: ASWebAuthenticationSession
            if #available(iOS 17.4, *) {
                session = ASWebAuthenticationSession(url: url, callback: .customScheme(scheme), completionHandler: finish)
            } else {
                session = ASWebAuthenticationSession(url: url, callbackURLScheme: scheme, completionHandler: finish)
            }
            session.presentationContextProvider = self
            // Not ephemeral: a person who is signed in to Google in Safari
            // only taps their account.
            session.prefersEphemeralWebBrowserSession = false
            self.session = session
            if !session.start() {
                self.session = nil
                call.reject("The sign-in sheet did not open.", "failed")
            }
        }
    }
}

// In an extension: the protocol can be tied to the main thread, and that
// must not apply to signIn(_:), which Capacitor calls on its own queue.
extension CgateAuthPlugin: ASWebAuthenticationPresentationContextProviding {
    /// The window that shows the sheet: the app's window.
    func presentationAnchor(for session: ASWebAuthenticationSession) -> ASPresentationAnchor {
        return bridge?.webView?.window ?? ASPresentationAnchor()
    }
}
