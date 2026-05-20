import httpx

r = httpx.post(
    "http://localhost:8080/webhook/set/felix-csc2",
    headers={"apikey": "felix123", "Content-Type": "application/json"},
    json={
        "url": "http://host.docker.internal:3001/webhook/message",
        "webhook_by_events": True,
        "webhook_base64": False,
        "events": ["MESSAGES_UPSERT", "MESSAGES_UPDATE", "MESSAGES_SET", "SEND_MESSAGE", "CONTACTS_UPDATE", "CONTACTS_UPSERT", "CHATS_UPDATE", "CHATS_UPSERT"]
    }
)

print(r.status_code, r.text)
