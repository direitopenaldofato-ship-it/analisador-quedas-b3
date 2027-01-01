# Senhor Mercado para iPhone (Xcode)

App nativo para iPhone (SwiftUI + WebKit). As telas do Senhor Mercado vão **guardadas dentro do app**:

- ícone próprio na tela de início;
- abre sem internet;
- a carteira fica só no aparelho;
- não há tela de login (o iPhone já tem o bloqueio dele);
- páginas de fora (CVM, B3, RI) abrem numa janela dentro do app.

Não é publicado em lugar nenhum: nem na App Store nem na web.

| Pasta | O que é |
|---|---|
| `ios/SenhorMercado.xcodeproj` | projeto do Xcode |
| `ios/SenhorMercado/SenhorMercadoApp.swift` | o app: janela, links, avisos e arquivos baixados |
| `ios/SenhorMercado/Assets.xcassets` | ícone e cor |
| `site/` | as telas e os dados que vão dentro do app (o projeto lê `../site`) |

## Instalar pelo Xcode (cliques)

1. No Mac, abra `ios/SenhorMercado.xcodeproj`. As pastas `ios` e `site` precisam estar lado a lado.
2. Ligue o iPhone no cabo, desbloqueie e, se ele pedir, toque em **Confiar**.
3. No Xcode, clique em **SenhorMercado** (ícone azul à esquerda) › aba **Signing & Capabilities** › **Team** e escolha a sua conta. É a mesma do app de finanças: *(Personal Team)*.
4. No alto, escolha o seu iPhone e clique em **▶︎**.

## Instalar pelo Terminal (um comando)

```bash
bash ios/instalar-no-iphone.sh
```

O comando:

1. acha o Xcode, o seu time de assinatura e o iPhone;
2. compila em modo Release;
3. instala e abre o app.

Se o time não for encontrado, rode `TEAM=SEUTIME bash ios/instalar-no-iphone.sh`.

## Bom saber

- **Conta Apple gratuita:**
  - a assinatura vale **7 dias**;
  - depois disso, rode o comando (ou o ▶︎ do Xcode) de novo;
  - a carteira guardada no app continua lá.
- **Primeira vez neste iPhone:**
  - se aparecer "Desenvolvedor não confiável", vá em Ajustes › Geral › VPN e Gerenciamento de Dispositivos › confiar;
  - no iOS 16 ou mais novo, ative também Ajustes › Privacidade e Segurança › **Modo de Desenvolvedor**.
- **Dados:**
  - o app leva uma fotografia das cotações e balanços do dia em que foi compilado;
  - para atualizar, gere os dados (`python site/gerar_dados.py`) e instale de novo.
- **Achar erros:** com o iPhone no cabo, abra Safari › Desenvolvedor › *iPhone* › Senhor Mercado.
