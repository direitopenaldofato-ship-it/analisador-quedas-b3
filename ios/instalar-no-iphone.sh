#!/bin/bash
# Senhor Mercado: compila o app e instala no iPhone ligado a este Mac (cabo ou mesma rede Wi-Fi).
# Uso:  bash ios/instalar-no-iphone.sh            (ou TEAM=ABCDE12345 bash ios/instalar-no-iphone.sh)
# Precisa: Xcode instalado e a sua conta Apple em Xcode › Settings › Accounts (a gratuita serve).
set -euo pipefail
cd "$(dirname "$0")/.."
PROJETO="ios/SenhorMercado.xcodeproj"
BUNDLE="io.github.direitopenaldofato-ship-it.senhormercado"
PASTA="$HOME/Library/Caches/SenhorMercado-build"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

# 1. Xcode (se o terminal estiver apontando só para as Command Line Tools, usa o Xcode.app)
if ! xcodebuild -version >/dev/null 2>&1; then
  XC="$(ls -d /Applications/Xcode*.app 2>/dev/null | head -1 || true)"
  [ -n "$XC" ] || { echo "❌ Instale o Xcode pela App Store e rode de novo."; exit 1; }
  export DEVELOPER_DIR="$XC/Contents/Developer"
fi
echo "🛠️  $(xcodebuild -version | head -1)"

# 2. time de assinatura: o do certificado "Apple Development" que o Xcode já criou (app de finanças)
TEAM="${TEAM:-}"
if [ -z "$TEAM" ]; then
  TEAM="$(security find-certificate -a -c "Apple Development" -p 2>/dev/null \
    | openssl x509 -noout -subject 2>/dev/null | sed -n 's/.*OU *= *\([A-Z0-9]\{10\}\).*/\1/p' | head -1 || true)"
fi
[ -n "$TEAM" ] || { echo "❌ Não achei o time. Abra o projeto no Xcode uma vez (Signing & Capabilities › Team) ou rode com TEAM=SEUTIME."; exit 1; }
echo "✍️  Time de assinatura: $TEAM"

# 3. iPhone conectado
xcrun devicectl list devices --json-output "$TMP/aparelhos.json" >/dev/null 2>&1 || true
UDID="$(python3 - "$TMP/aparelhos.json" <<'PY' 2>/dev/null || true
import json, sys
try:
    ds = json.load(open(sys.argv[1]))["result"]["devices"]
except Exception:
    sys.exit()
ok = [d for d in ds if d.get("hardwareProperties", {}).get("platform") == "iOS"
      and d.get("connectionProperties", {}).get("pairingState") == "paired"]
ok.sort(key=lambda d: d.get("connectionProperties", {}).get("tunnelState") != "connected")
if ok:
    d = ok[0]
    print(d["hardwareProperties"].get("udid") or d["identifier"])
    print(d.get("deviceProperties", {}).get("name", "iPhone"), file=sys.stderr)
PY
)"
[ -n "$UDID" ] || { echo "❌ Nenhum iPhone pareado. Ligue o iPhone no cabo, desbloqueie e toque em Confiar."; exit 1; }
echo "📱 iPhone: $UDID"

# 4. compila (assinatura automática; registra o aparelho se precisar)
echo "⏳ Compilando…"
xcodebuild -project "$PROJETO" -scheme SenhorMercado -configuration Release \
  -destination "platform=iOS,id=$UDID" -derivedDataPath "$PASTA" \
  -allowProvisioningUpdates -allowProvisioningDeviceRegistration \
  DEVELOPMENT_TEAM="$TEAM" CODE_SIGN_STYLE=Automatic build -quiet
APP="$PASTA/Build/Products/Release-iphoneos/SenhorMercado.app"
[ -d "$APP" ] || { echo "❌ O app não foi gerado."; exit 1; }

# 5. instala e abre (a carteira guardada no app continua lá)
echo "📲 Instalando…"
xcrun devicectl device install app --device "$UDID" "$APP" >/dev/null
xcrun devicectl device process launch --device "$UDID" "$BUNDLE" >/dev/null 2>&1 || true

VALE="$(security cms -D -i "$APP/embedded.mobileprovision" 2>/dev/null | plutil -extract ExpirationDate raw -o - - 2>/dev/null || true)"
echo "✅ Senhor Mercado instalado.${VALE:+ Assinatura válida até $VALE (conta gratuita: 7 dias; depois rode este arquivo de novo).}"
