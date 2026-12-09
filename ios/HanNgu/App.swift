import UIKit
import WebKit

/// Hosts the offline study UI (www/) in a WKWebView served via the app:// scheme; playlist playback is native (Player).
@main
final class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?
    func application(_ app: UIApplication, didFinishLaunchingWithOptions o: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        window = UIWindow(frame: UIScreen.main.bounds)
        window?.rootViewController = WebVC()
        window?.makeKeyAndVisible()
        return true
    }
}

/// Serves bundle files under www/ for app://local/<path> (fetch() does not work on file:// URLs).
final class Assets: NSObject, WKURLSchemeHandler {
    let root = Bundle.main.resourceURL!.appendingPathComponent("www")
    func webView(_ w: WKWebView, start task: WKURLSchemeTask) {
        let path = task.request.url?.path.removingPercentEncoding ?? "/"
        let url = root.appendingPathComponent(path == "/" ? "index.html" : String(path.dropFirst()))
        guard let data = try? Data(contentsOf: url) else {
            task.didFailWithError(URLError(.fileDoesNotExist)); return
        }
        let types = ["html": "text/html", "json": "application/json", "mp3": "audio/mpeg", "js": "text/javascript", "css": "text/css"]
        let resp = HTTPURLResponse(url: task.request.url!, statusCode: 200, httpVersion: "HTTP/1.1",
                                   headerFields: ["Content-Type": types[url.pathExtension] ?? "application/octet-stream",
                                                  "Content-Length": "\(data.count)", "Access-Control-Allow-Origin": "*"])!
        task.didReceive(resp); task.didReceive(data); task.didFinish()
    }
    func webView(_ w: WKWebView, stop task: WKURLSchemeTask) {}
}

final class WebVC: UIViewController, WKScriptMessageHandler {
    var web: WKWebView!
    // window.HN shim: same API as the Android bridge; state() returns the last state pushed by native.
    let shim = """
    window.__hnState='{"n":0}';
    window.HN={startPlaylist:j=>webkit.messageHandlers.hn.postMessage({a:'start',j}),
      toggle:()=>webkit.messageHandlers.hn.postMessage({a:'toggle'}),
      jump:d=>webkit.messageHandlers.hn.postMessage({a:'jump',d}),
      stop:()=>webkit.messageHandlers.hn.postMessage({a:'stop'}),
      state:()=>window.__hnState};
    """

    override func viewDidLoad() {
        super.viewDidLoad()
        let cfg = WKWebViewConfiguration()
        cfg.setURLSchemeHandler(Assets(), forURLScheme: "app")
        cfg.allowsInlineMediaPlayback = true
        cfg.mediaTypesRequiringUserActionForPlayback = []
        cfg.userContentController.addUserScript(WKUserScript(source: shim, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        cfg.userContentController.add(self, name: "hn")
        web = WKWebView(frame: view.bounds, configuration: cfg)
        web.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        web.allowsBackForwardNavigationGestures = true
        view.addSubview(web)
        view.backgroundColor = .white
        Player.shared.onState = { [weak self] s in
            self?.web.evaluateJavaScript("window.__hnState=\(Player.quote(s));window.plNative&&plNative(\(s))")
        }
        web.load(URLRequest(url: URL(string: "app://local/index.html")!))
    }

    func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) {
        guard let b = m.body as? [String: Any], let a = b["a"] as? String else { return }
        switch a {
        case "start": if let j = b["j"] as? String { Player.shared.start(json: j) }
        case "toggle": Player.shared.toggle()
        case "jump": Player.shared.jump((b["d"] as? Int) ?? 1)
        default: Player.shared.stop()
        }
    }
}
