"""
reconectar_wpp.py
Verifica a conexão do WhatsApp e reconecta automaticamente se necessário.
"""

import subprocess
import time
import json
import urllib.request
import urllib.error
import webbrowser
import os
import sys

# Corrige encoding no terminal Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    os.system("chcp 65001 >nul 2>&1")

API = "http://localhost:8080"
APIKEY = "felix123"
INSTANCE = "felix-csc2"
QR_FILE = os.path.join(os.path.dirname(__file__), "qr.html")


def cabecalho():
    print()
    print("=" * 45)
    print("   FELIX CSC — Verificador de Conexão WPP")
    print("=" * 45)


def get(url):
    req = urllib.request.Request(url, headers={"apikey": APIKEY})
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.loads(r.read())


def post(url, data):
    body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, headers={
        "apikey": APIKEY,
        "Content-Type": "application/json"
    })
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.loads(r.read())


def checar_docker():
    print("\n[1] Verificando Docker...")
    for tentativa in range(10):
        r = subprocess.run(["docker", "info"], capture_output=True)
        if r.returncode == 0:
            print("    OK — Docker está rodando.")
            return True
        print(f"    Aguardando Docker iniciar... ({tentativa + 1}/10)")
        time.sleep(5)
    print("    ERRO — Docker não respondeu. Abra o Docker Desktop.")
    return False


def subir_containers():
    print("\n[2] Subindo containers...")
    compose = os.path.join(os.path.dirname(__file__), "docker-compose.yml")
    subprocess.run(["docker", "compose", "-f", compose, "up", "-d"],
                   capture_output=True)
    time.sleep(8)
    print("    OK — Containers verificados.")


def checar_servidor():
    print("\n[3] Aguardando servidor Felix (porta 3000)...")
    for tentativa in range(20):
        try:
            urllib.request.urlopen("http://localhost:3000/health", timeout=3)
            print("    OK — Servidor Felix está online.")
            return True
        except Exception:
            print(f"    Aguardando... ({tentativa + 1}/20)")
            time.sleep(3)
    print("    ERRO — Servidor Felix não respondeu.")
    return False


def status_wpp():
    try:
        dados = get(f"{API}/instance/fetchInstances")
        return dados[0]["connectionStatus"]
    except Exception:
        return "erro"


def gerar_qr():
    print("\n[!] Gerando QR code...")
    try:
        dados = get(f"{API}/instance/connect/{INSTANCE}")
        b64 = dados.get("base64", "")
        if not b64:
            print("    ERRO — QR code não retornado pela API.")
            return False

        html = f"""<html>
<head><meta charset="utf-8"><title>Felix CSC - QR Code</title></head>
<body style="background:#111;display:flex;flex-direction:column;
align-items:center;justify-content:center;height:100vh;font-family:Arial;margin:0">
  <h2 style="color:white;margin-bottom:8px">Escaneie o QR Code</h2>
  <p style="color:#aaa;margin:4px 0">WhatsApp → Dispositivos Conectados → Conectar Dispositivo</p>
  <img src="{b64}" style="width:280px;border-radius:12px;margin:16px 0">
  <p style="color:#888;font-size:12px">QR expira em ~60s. Feche e rode novamente se expirar.</p>
</body></html>"""

        with open(QR_FILE, "w", encoding="utf-8") as f:
            f.write(html)

        webbrowser.open(f"file:///{QR_FILE.replace(chr(92), '/')}")
        print("    OK — QR code aberto no navegador.")
        return True
    except Exception as e:
        print(f"    ERRO — {e}")
        return False


def aguardar_conexao():
    print("\n[4] Aguardando leitura do QR (máx 90s)...")
    for i in range(30):
        time.sleep(3)
        s = status_wpp()
        print(f"    Status: {s} ({i + 1}/30)")
        if s == "open":
            return True
    return False


def main():
    cabecalho()

    if not checar_docker():
        input("\nPressione Enter para fechar...")
        sys.exit(1)

    subir_containers()

    if not checar_servidor():
        input("\nPressione Enter para fechar...")
        sys.exit(1)

    print("\n[4] Verificando WhatsApp...")
    s = status_wpp()
    print(f"    Status atual: {s}")

    if s == "open":
        print("\n" + "=" * 45)
        print("  OK — WhatsApp já está conectado!")
        print("       Felix está pronto para atender.")
        print("=" * 45)
        input("\nPressione Enter para fechar...")
        return

    if not gerar_qr():
        input("\nPressione Enter para fechar...")
        sys.exit(1)

    if aguardar_conexao():
        print("\n" + "=" * 45)
        print("  CONECTADO! Felix está pronto para atender.")
        print("=" * 45)
    else:
        print("\n[!] Tempo esgotado. Se o QR expirou, rode novamente.")

    input("\nPressione Enter para fechar...")


if __name__ == "__main__":
    main()
