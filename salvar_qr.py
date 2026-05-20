import httpx
import base64
import time

headers = {"apikey": "felix123", "Content-Type": "application/json"}

# Deleta instância antiga
print("Deletando instância antiga...")
r = httpx.delete("http://localhost:8080/instance/delete/felix-csc", headers=headers)
print("Delete:", r.text[:150])
time.sleep(2)

# Cria nova instância
print("\nCriando instância nova...")
r2 = httpx.post(
    "http://localhost:8080/instance/create",
    headers=headers,
    json={"instanceName": "felix-csc", "qrcode": True, "integration": "WHATSAPP-BAILEYS"},
    timeout=30
)
print("Criar:", r2.text[:500])

d = r2.json()
# No v2 o QR vem dentro de 'qrcode'
b = d.get("qrcode", {}).get("base64", "") or d.get("base64", "")

if b:
    img = base64.b64decode(b.split(",")[1])
    with open("qr.png", "wb") as f:
        f.write(img)
    print("\nQR code salvo! Abra C:\\felix\\qr.png AGORA e escaneie!")
else:
    print("\nSem QR no create. Tentando connect...")
    time.sleep(3)
    r3 = httpx.get("http://localhost:8080/instance/connect/felix-csc", headers=headers)
    print("Connect:", r3.text[:500])
