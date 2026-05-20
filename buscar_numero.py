import httpx

headers = {"apikey": "felix123"}

# Busca todos os contatos da instância
r = httpx.get("http://localhost:8080/contact/findContacts/felix-csc", headers=headers)
print("Status:", r.status_code)
print("Contatos:", r.text[:2000])
