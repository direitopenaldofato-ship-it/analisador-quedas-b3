// Senhor Mercado para iPhone.
// As telas (pasta site/ do repositório) vão guardadas dentro do app e abrem num WKWebView:
// funciona sem internet e a carteira fica só no aparelho. Quando há internet, o app baixa sozinho
// os dados que o robô do GitHub gera várias vezes por dia (branch dados-app). Páginas de fora
// (CVM, B3, RI) abrem num navegador dentro do próprio app.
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
    static let roxo = UIColor(red: 0x7c / 255, green: 0x3a / 255, blue: 0xed / 255, alpha: 1)
}

// MARK: - dados novos da internet
// O robô .github/workflows/dados-app.yml (branch main) grava versao.json e pacote.json no branch dados-app.
private let enderecoDados = URL(string: "https://raw.githubusercontent.com/direitopenaldofato-ship-it/analisador-quedas-b3/dados-app/")!

struct VersaoDados: Codable, Sendable {
    let formato: Int
    let gerado: String              // 2027-01-02T18:41-03:00
    let ultimo_pregao: String?      // 2027-01-02

    // "pregão de 02/01, gerados em 02/01 às 18:41"
    var resumo: String {
        func dm(_ s: Substring) -> String { s.count >= 10 ? "\(s.dropFirst(8).prefix(2))/\(s.dropFirst(5).prefix(2))" : String(s) }
        let g = Substring(gerado)
        let hora = g.count >= 16 ? " às \(g.dropFirst(11).prefix(5))" : ""
        return "pregão de \(dm(Substring(ultimo_pregao ?? ""))), gerados em \(dm(g))\(hora)"
    }
}

private struct PacoteDados: Decodable {
    let formato: Int
    let gerado: String
    let arquivos: [String: String]  // "dados.js", "acoes/PETR4.js"… → conteúdo
}

enum ResultadoBusca: Sendable {
    case novos(URL, VersaoDados)
    case semNovidade(VersaoDados)
    case formatoNovo                // o robô já gera dados que só a versão nova do app entende
}

@MainActor
final class Atualizador {
    static let shared = Atualizador()

    private let raizBaixados: URL
    let versaoDoApp: VersaoDados?
    private(set) var pastaAtiva: URL?       // dados baixados em uso; nil = os que vieram dentro do app
    private(set) var ultimaBusca: Date?
    private var buscando = false

    private init() {
        let suporte = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        raizBaixados = suporte.appendingPathComponent("DadosBaixados", isDirectory: true)
        versaoDoApp = Bundle.main.url(forResource: "site", withExtension: nil)
            .flatMap { Self.ler($0.appendingPathComponent("dados/versao.json")) }
        pastaAtiva = melhorPasta()
    }

    var versaoAtual: VersaoDados? { pastaAtiva.flatMap { Self.ler($0.appendingPathComponent("versao.json")) } ?? versaoDoApp }

    nonisolated private static func ler(_ url: URL) -> VersaoDados? {
        (try? Data(contentsOf: url)).flatMap { try? JSONDecoder().decode(VersaoDados.self, from: $0) }
    }

    // a pasta baixada mais nova, do mesmo formato e mais nova que os dados que vieram no app
    private func melhorPasta() -> URL? {
        guard let app = versaoDoApp else { return nil }
        let pastas = (try? FileManager.default.contentsOfDirectory(at: raizBaixados, includingPropertiesForKeys: nil)) ?? []
        return pastas.compactMap { p -> (URL, VersaoDados)? in
            guard let v = Self.ler(p.appendingPathComponent("versao.json")), v.formato == app.formato, v.gerado > app.gerado,
                  FileManager.default.fileExists(atPath: p.appendingPathComponent("dados.js").path) else { return nil }
            return (p, v)
        }.max { $0.1.gerado < $1.1.gerado }?.0
    }

    /// Arquivo baixado para o caminho pedido pelas telas ("dados/…"); nil = usar o que veio no app.
    func arquivo(_ relativo: String) -> URL? {
        guard let pasta = pastaAtiva?.standardizedFileURL, relativo.hasPrefix("dados/") else { return nil }
        let url = pasta.appendingPathComponent(String(relativo.dropFirst(6))).standardizedFileURL
        guard url.path.hasPrefix(pasta.path + "/"), FileManager.default.fileExists(atPath: url.path) else { return nil }
        return url
    }

    /// Procura dados novos. `pronto(trocou, aviso)` roda na fila principal.
    /// Sem `forcado`, não procura de novo antes de 15 minutos.
    func buscar(forcado: Bool, pronto: @escaping @MainActor (Bool, String) -> Void) {
        guard !buscando else { return }
        guard let app = versaoDoApp else {
            pronto(false, "⚠️ Faltou o arquivo dados/versao.json dentro do app.")
            return
        }
        if !forcado, let u = ultimaBusca, Date().timeIntervalSince(u) < 15 * 60 { return }
        buscando = true
        let atual = versaoAtual ?? app
        let raiz = raizBaixados
        Task {
            var trocou = false
            var aviso: String
            do {
                switch try await Self.baixar(atual: atual, formato: app.formato, raiz: raiz) {
                case let .novos(pasta, nova):
                    pastaAtiva = pasta
                    Self.apagarOutras(em: raiz, menos: pasta)
                    trocou = true
                    aviso = "📥 Dados novos: \(nova.resumo)."
                case let .semNovidade(v):
                    aviso = "✅ Você já tem os dados mais novos (\(v.resumo))."
                case .formatoNovo:
                    aviso = "🆕 Saiu uma versão nova das telas: instale o app de novo pelo Mac para receber os dados novos."
                }
                ultimaBusca = Date()
            } catch {
                aviso = "📴 Sem internet agora. Continuam os dados do \(atual.resumo)."
            }
            buscando = false
            pronto(trocou, aviso)
        }
    }

    // fora da fila principal: baixa versao.json; se houver novidade, baixa pacote.json e grava numa pasta nova
    nonisolated private static func baixar(atual: VersaoDados, formato: Int, raiz: URL) async throws -> ResultadoBusca {
        let sessao = URLSession(configuration: .ephemeral)
        defer { sessao.finishTasksAndInvalidate() }
        func pegar(_ nome: String, espera: TimeInterval) async throws -> Data {
            let pedido = URLRequest(url: enderecoDados.appendingPathComponent(nome),
                                    cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: espera)
            let (dados, resposta) = try await sessao.data(for: pedido)
            guard (resposta as? HTTPURLResponse)?.statusCode == 200 else { throw URLError(.badServerResponse) }
            return dados
        }
        let nova = try JSONDecoder().decode(VersaoDados.self, from: try await pegar("versao.json", espera: 15))
        guard nova.formato == formato else { return .formatoNovo }
        guard nova.gerado > atual.gerado else { return .semNovidade(atual) }

        let pacote = try JSONDecoder().decode(PacoteDados.self, from: try await pegar("pacote.json", espera: 90))
        guard pacote.formato == nova.formato, pacote.gerado == nova.gerado,
              pacote.arquivos["dados.js"]?.hasPrefix("window.DADOS = ") == true else { throw URLError(.cannotParseResponse) }

        let fm = FileManager.default
        try fm.createDirectory(at: raiz, withIntermediateDirectories: true)
        let temp = raiz.appendingPathComponent("baixando-\(UUID().uuidString)", isDirectory: true)
        do {
            for (nome, texto) in pacote.arquivos where !nome.hasPrefix("/") && !nome.contains("..") {
                let destino = temp.appendingPathComponent(nome)
                try fm.createDirectory(at: destino.deletingLastPathComponent(), withIntermediateDirectories: true)
                try Data(texto.utf8).write(to: destino)
            }
            try JSONEncoder().encode(nova).write(to: temp.appendingPathComponent("versao.json"))
            let final = raiz.appendingPathComponent(nova.gerado.replacingOccurrences(of: ":", with: "-"), isDirectory: true)
            if fm.fileExists(atPath: final.path) { try fm.removeItem(at: final) }
            try fm.moveItem(at: temp, to: final)
            return .novos(final, nova)
        } catch {
            try? fm.removeItem(at: temp)
            throw error
        }
    }

    nonisolated private static func apagarOutras(em raiz: URL, menos manter: URL) {
        let fm = FileManager.default
        for p in (try? fm.contentsOfDirectory(at: raiz, includingPropertiesForKeys: nil)) ?? []
        where p.standardizedFileURL.path != manter.standardizedFileURL.path {
            try? fm.removeItem(at: p)
        }
    }
}

// MARK: - arquivos do site, servidos por um endereço próprio (senhormercado://app/...)
// Um endereço fixo faz o WebKit guardar a carteira sempre no mesmo lugar.
@MainActor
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
        let relativo = String(caminho.dropFirst())
        let doApp = raiz.appendingPathComponent(relativo).standardizedFileURL
        // dados baixados da internet têm preferência; o resto vem de dentro do app
        let arquivo = Atualizador.shared.arquivo(relativo) ?? doApp
        guard arquivo != doApp || doApp.path.hasPrefix(raiz.path + "/"),
              let dados = try? Data(contentsOf: arquivo) else {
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
        config.userContentController.add(Toque(), name: "toque")
        if let site = Bundle.main.url(forResource: "site", withExtension: nil) {
            config.setURLSchemeHandler(ArquivosDoSite(raiz: site), forURLScheme: ArquivosDoSite.esquema)
        }
        let web = WKWebView(frame: .zero, configuration: config)
        context.coordinator.conectar(web)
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

// MARK: - vibração leve ao trocar de aba (js/base.js chama S.toque, que manda "aba" ou "leve")
@MainActor
final class Toque: NSObject, WKScriptMessageHandler {
    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        if (message.body as? String) == "aba" {
            UISelectionFeedbackGenerator().selectionChanged()
        } else {
            UIImpactFeedbackGenerator(style: .light).impactOccurred()
        }
    }
}

// MARK: - dados novos, links, avisos do site e arquivos baixados (CSV da carteira)
@MainActor
final class Navegacao: NSObject, WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate {
    private weak var web: WKWebView?
    private var baixados: [WKDownload: URL] = [:]
    private var avisoDepoisDeCarregar: String?
    private var recarregarDepois = false

    override init() {
        super.init()
        NotificationCenter.default.addObserver(self, selector: #selector(ficouAtivo),
                                               name: UIApplication.didBecomeActiveNotification, object: nil)
    }

    func conectar(_ web: WKWebView) {
        self.web = web
        web.navigationDelegate = self
        web.uiDelegate = self
        marcar(web)
        let puxar = UIRefreshControl()                  // puxar a tela para baixo: buscar dados agora
        puxar.tintColor = Cores.roxo
        puxar.addTarget(self, action: #selector(puxou(_:)), for: .valueChanged)
        web.scrollView.refreshControl = puxar
    }

    // avisa as telas que estão dentro do app (js/base.js troca "navegador" por "aparelho", pula o login
    // do site e mostra de onde vieram os dados)
    private func marcar(_ web: WKWebView) {
        let a = Atualizador.shared
        let info: [String: String] = [
            "versao": Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "1.0",
            "origem": a.pastaAtiva == nil ? "app" : "internet",
            "busca": a.ultimaBusca.map { ISO8601DateFormatter().string(from: $0) } ?? "",
        ]
        let json = (try? JSONSerialization.data(withJSONObject: info)).flatMap { String(data: $0, encoding: .utf8) } ?? "{}"
        web.configuration.userContentController.removeAllUserScripts()
        web.configuration.userContentController.addUserScript(
            WKUserScript(source: "window.SM_APP = \(json);", injectionTime: .atDocumentStart, forMainFrameOnly: true))
    }

    @objc private func ficouAtivo() {
        if recarregarDepois { recarregar(aviso: nil) }
        buscarDados(forcado: false)
    }

    @objc private func puxou(_ controle: UIRefreshControl) {
        buscarDados(forcado: true)
    }

    private func buscarDados(forcado: Bool) {
        Atualizador.shared.buscar(forcado: forcado) { [weak self] trocou, aviso in
            guard let self else { return }
            let puxando = self.web?.scrollView.refreshControl?.isRefreshing == true
            self.web?.scrollView.refreshControl?.endRefreshing()
            if trocou || (puxando && self.recarregarDepois) {
                self.recarregar(aviso: aviso, mesmoOcupado: puxando)
            } else if forcado {
                self.avisar(aviso)
            }
        }
    }

    // recarrega as telas com os dados novos, a não ser que a pessoa esteja digitando ou com os Ajustes abertos
    private func recarregar(aviso: String?, mesmoOcupado: Bool = false) {
        guard let web else { return }
        let js = "(function(){var a=document.activeElement;return !!(a&&/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName))" +
            "||!!document.querySelector('.gaveta.on,.folha.on')})()"
        web.evaluateJavaScript(js) { [weak self] ocupado, _ in
            guard let self, let web = self.web else { return }
            if !mesmoOcupado, (ocupado as? Bool) == true {
                self.recarregarDepois = true
                self.avisar("📥 Dados novos baixados. Puxe a tela para baixo quando quiser vê-los.")
                return
            }
            self.recarregarDepois = false
            self.avisoDepoisDeCarregar = aviso
            self.marcar(web)
            web.reload()
        }
    }

    private func avisar(_ texto: String) {
        guard let web, let json = try? JSONSerialization.data(withJSONObject: [texto]),
              let lista = String(data: json, encoding: .utf8) else { return }
        web.evaluateJavaScript("window.S && S.toast && S.toast(\(lista)[0])", completionHandler: nil)
    }

    func webView(_ web: WKWebView, didFinish navegacao: WKNavigation!) {
        if let aviso = avisoDepoisDeCarregar {
            avisoDepoisDeCarregar = nil
            avisar(aviso)
        }
    }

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
            pagina.preferredControlTintColor = Cores.roxo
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
        aviso.addAction(UIAlertAction(title: "OK", style: .default) { [weak aviso] _ in
            completionHandler(aviso?.textFields?.first?.text)
        })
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
        Self.mostrar(folha)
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
