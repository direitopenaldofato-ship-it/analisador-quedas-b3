// Senhor Mercado para iPhone.
// As telas (pasta site/ do repositório) vão guardadas dentro do app e abrem num WKWebView:
// funciona sem internet e a carteira fica só no aparelho. Páginas de fora (CVM, B3, RI) abrem
// num navegador dentro do próprio app.
import SafariServices
import SwiftUI
import UIKit
import WebKit

@main
struct SenhorMercadoApp: App {
    var body: some Scene {
        WindowGroup {
            SiteView()
                .ignoresSafeArea()                 // o site cuida dos recuos com env(safe-area-inset-*)
                .background(Color(uiColor: Cores.fundo))
        }
    }
}

enum Cores {
    // mesmas cores de fundo do site: claro #f5f4fa, escuro #0e1016
    static let fundo = UIColor { t in
        t.userInterfaceStyle == .dark
            ? UIColor(red: 0x0e / 255, green: 0x10 / 255, blue: 0x16 / 255, alpha: 1)
            : UIColor(red: 0xf5 / 255, green: 0xf4 / 255, blue: 0xfa / 255, alpha: 1)
    }
}

// MARK: - arquivos do site, servidos por um endereço próprio (senhormercado://app/...)
// Um endereço fixo faz o navegador guardar a carteira e a senha sempre no mesmo lugar.
final class ArquivosDoSite: NSObject, WKURLSchemeHandler {
    static let esquema = "senhormercado"
    private let raiz: URL

    init(raiz: URL) {
        self.raiz = raiz.standardizedFileURL
    }

    func webView(_ webView: WKWebView, start tarefa: WKURLSchemeTask) {
        guard let url = tarefa.request.url else {
            tarefa.didFailWithError(URLError(.badURL))
            return
        }
        var caminho = url.path
        if caminho.isEmpty || caminho == "/" { caminho = "/index.html" }
        let arquivo = raiz.appendingPathComponent(String(caminho.dropFirst())).standardizedFileURL
        guard arquivo.path.hasPrefix(raiz.path + "/"), let dados = try? Data(contentsOf: arquivo) else {
            tarefa.didFailWithError(URLError(.fileDoesNotExist))
            return
        }
        let cabecalhos = ["Content-Type": Self.tipo(arquivo.pathExtension), "Cache-Control": "no-cache"]
        let resposta = HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1", headerFields: cabecalhos)!
        tarefa.didReceive(resposta)
        tarefa.didReceive(dados)
        tarefa.didFinish()
    }

    func webView(_ webView: WKWebView, stop tarefa: WKURLSchemeTask) {}

    private static func tipo(_ ext: String) -> String {
        switch ext.lowercased() {
        case "html": return "text/html; charset=utf-8"
        case "js": return "text/javascript; charset=utf-8"
        case "css": return "text/css; charset=utf-8"
        case "json": return "application/json; charset=utf-8"
        case "svg": return "image/svg+xml"
        case "png": return "image/png"
        case "jpg", "jpeg": return "image/jpeg"
        default: return "application/octet-stream"
        }
    }
}

// MARK: - a tela
struct SiteView: UIViewRepresentable {
    func makeCoordinator() -> Navegacao { Navegacao() }

    func makeUIView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()
        config.websiteDataStore = .default()
        // avisa as telas que estão dentro do app (js/base.js troca "navegador" por "aparelho" e pula o login do site)
        let versao = Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "1.0"
        let marca = "window.SM_APP = { versao: '\(versao)' };"
        config.userContentController.addUserScript(
            WKUserScript(source: marca, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        if let site = Bundle.main.url(forResource: "site", withExtension: nil) {
            config.setURLSchemeHandler(ArquivosDoSite(raiz: site), forURLScheme: ArquivosDoSite.esquema)
        }
        let web = WKWebView(frame: .zero, configuration: config)
        web.navigationDelegate = context.coordinator
        web.uiDelegate = context.coordinator
        web.isOpaque = false
        web.backgroundColor = Cores.fundo
        web.scrollView.backgroundColor = Cores.fundo
        web.scrollView.contentInsetAdjustmentBehavior = .never
        web.allowsBackForwardNavigationGestures = true
        if #available(iOS 16.4, *) { web.isInspectable = true }   // Safari › Desenvolvedor, para achar erros
        web.load(URLRequest(url: URL(string: "\(ArquivosDoSite.esquema)://app/index.html")!))
        return web
    }

    func updateUIView(_ web: WKWebView, context: Context) {}
}

// MARK: - links, avisos do site e arquivos baixados (CSV da carteira, acesso.js)
final class Navegacao: NSObject, WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate {
    private var baixados: [WKDownload: URL] = [:]

    // páginas de fora (CVM, B3, RI das empresas) abrem num navegador dentro do app
    func webView(_ web: WKWebView, decidePolicyFor acao: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        if acao.shouldPerformDownload {
            decisionHandler(.download)
            return
        }
        guard let url = acao.request.url, let esquema = url.scheme?.lowercased() else {
            decisionHandler(.cancel)
            return
        }
        if [ArquivosDoSite.esquema, "about", "blob", "data"].contains(esquema) {
            decisionHandler(.allow)
            return
        }
        decisionHandler(.cancel)
        Self.abrirFora(url)
    }

    func webView(_ web: WKWebView, decidePolicyFor resposta: WKNavigationResponse,
                 decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        decisionHandler(resposta.canShowMIMEType ? .allow : .download)
    }

    // links com target="_blank"
    func webView(_ web: WKWebView, createWebViewWith config: WKWebViewConfiguration,
                 for acao: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = acao.request.url {
            if url.scheme?.lowercased() == ArquivosDoSite.esquema {
                web.load(acao.request)
            } else {
                Self.abrirFora(url)
            }
        }
        return nil
    }

    private static func abrirFora(_ url: URL) {
        if ["http", "https"].contains(url.scheme?.lowercased() ?? "") {
            let pagina = SFSafariViewController(url: url)
            pagina.preferredControlTintColor = UIColor(red: 0x7c / 255, green: 0x3a / 255, blue: 0xed / 255, alpha: 1)
            pagina.dismissButtonStyle = .close
            mostrar(pagina)
        } else {
            UIApplication.shared.open(url)      // e-mail, telefone
        }
    }

    // alert() e confirm() do site viram avisos do iPhone
    func webView(_ web: WKWebView, runJavaScriptAlertPanelWithMessage mensagem: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        let aviso = UIAlertController(title: nil, message: mensagem, preferredStyle: .alert)
        aviso.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler() })
        guard Self.mostrar(aviso) else { return completionHandler() }
    }

    func webView(_ web: WKWebView, runJavaScriptConfirmPanelWithMessage mensagem: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        let aviso = UIAlertController(title: nil, message: mensagem, preferredStyle: .alert)
        aviso.addAction(UIAlertAction(title: "Cancelar", style: .cancel) { _ in completionHandler(false) })
        aviso.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler(true) })
        guard Self.mostrar(aviso) else { return completionHandler(false) }
    }

    func webView(_ web: WKWebView, runJavaScriptTextInputPanelWithPrompt pergunta: String, defaultText: String?,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (String?) -> Void) {
        let aviso = UIAlertController(title: nil, message: pergunta, preferredStyle: .alert)
        aviso.addTextField { $0.text = defaultText }
        aviso.addAction(UIAlertAction(title: "Cancelar", style: .cancel) { _ in completionHandler(nil) })
        aviso.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler(aviso.textFields?.first?.text) })
        guard Self.mostrar(aviso) else { return completionHandler(nil) }
    }

    // arquivo baixado pelo site: abre a folha de compartilhar (Salvar em Arquivos, AirDrop…)
    func webView(_ web: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) {
        download.delegate = self
    }

    func webView(_ web: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload) {
        download.delegate = self
    }

    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse, suggestedFilename nome: String,
                  completionHandler: @escaping (URL?) -> Void) {
        let pasta = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString, isDirectory: true)
        try? FileManager.default.createDirectory(at: pasta, withIntermediateDirectories: true)
        let destino = pasta.appendingPathComponent(nome.isEmpty ? "arquivo" : nome)
        baixados[download] = destino
        completionHandler(destino)
    }

    func downloadDidFinish(_ download: WKDownload) {
        guard let arquivo = baixados.removeValue(forKey: download) else { return }
        let folha = UIActivityViewController(activityItems: [arquivo], applicationActivities: nil)
        _ = Self.mostrar(folha)
    }

    func download(_ download: WKDownload, didFailWithError erro: Error, resumeData: Data?) {
        baixados.removeValue(forKey: download)
    }

    @discardableResult
    private static func mostrar(_ tela: UIViewController) -> Bool {
        let janela = UIApplication.shared.connectedScenes
            .compactMap { $0 as? UIWindowScene }
            .flatMap { $0.windows }
            .first { $0.isKeyWindow }
        guard var topo = janela?.rootViewController else { return false }
        while let acima = topo.presentedViewController { topo = acima }
        if let pop = tela.popoverPresentationController {      // iPad: a folha precisa de uma âncora
            pop.sourceView = topo.view
            pop.sourceRect = CGRect(x: topo.view.bounds.midX, y: topo.view.bounds.midY, width: 0, height: 0)
            pop.permittedArrowDirections = []
        }
        topo.present(tela, animated: true)
        return true
    }
}
