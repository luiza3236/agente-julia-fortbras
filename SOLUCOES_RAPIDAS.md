# Soluções Rápidas para Problemas Comuns

## 🚨 PROBLEMA: "Enviou mensagem mas ninguém respondeu"

### Checklist rápido (5 minutos):

#### 1. Docker está rodando?
```bash
docker ps
```
Se estiver vazio, inicie com:
```bash
docker-compose up -d
```
Espere 30 segundos para tudo inicializar.

#### 2. FastAPI está respondendo?
```bash
curl http://localhost:3000/health
```
Resposta esperada: `{"status":"ok"}`

Se falhar → `docker logs felix | tail -20`

#### 3. Evolution está conectado ao WhatsApp?
```bash
docker exec felix-evolution-1 curl -s http://localhost:8080/instance/fetchInstances \
    -H "apikey: felix123" | jq .
```

Se ver `"status":"close"` → **Precisa escanear QR code novamente**

Vá para: http://localhost:8080
- Clique na instância `agente-csc`
- Escaneie o QR code com o WhatsApp

#### 4. Teste direto (sem WhatsApp real)
```bash
curl -X POST "http://localhost:3000/admin/test-message?phone=5511999999999&message=oi"
```

| Resultado | Significa |
|---|---|
| Resposta com "response" | ✅ Tudo ok, problema é Evolution |
| Erro de conexão | ❌ FastAPI offline |
| Timeout | ❌ Algum serviço está lento |

---

## 🔴 PROBLEMA: "Evolution desconectou do WhatsApp"

### Solução 1: Reconectar rapidamente (2 min)
```bash
# 1. Acesse o painel
# http://localhost:8080

# 2. Encontre a instância "agente-csc"
# 3. Clique em "Restart"
# 4. Espere 10 segundos
# 5. Clique em "QR Code" e escaneie novamente
```

### Solução 2: Reiniciar todos os containers
```bash
docker-compose restart evolution
docker-compose restart felix
```

### Solução 3: Problema mais grave - limpar dados
⚠️ **CUIDADO**: Isso apaga o histórico de sessão
```bash
docker-compose down -v
docker-compose up -d
# Vai precisar escanear QR code de novo
```

---

## 🟡 PROBLEMA: "Recebo a mensagem mas gero erro ao chamar Claude"

### Checar logs detalhados:
```bash
docker logs felix | grep -A 5 "Erro ao chamar Claude"
```

### Soluções por tipo de erro:

#### Erro: "Invalid API key"
```bash
# Verificar se a chave está no .env
cat .env | grep ANTHROPIC_API_KEY

# Se não tiver, adicione:
echo "ANTHROPIC_API_KEY=sk-..." >> .env
docker-compose restart felix
```

#### Erro: "Connection timeout"
```bash
# Claude API pode estar lenta
# Tente aumentar o timeout em ai_pipeline.py linha 155

# Ou configure no .env:
echo "CLAUDE_API_TIMEOUT=60" >> .env
```

#### Erro: "rate limit exceeded"
```bash
# Você está enviando muitas requisições para Claude
# Aguarde alguns minutos ou aumente o limite na conta
```

---

## 🟠 PROBLEMA: "Webhook não está sendo chamado"

### Verificar se webhook está configurado:
```bash
curl -X GET "http://localhost:8080/webhook/fetchSaved/agente-csc" \
  -H "apikey: felix123"
```

Resposta esperada: algo como `{"url": "http://...:3000/webhook/message"}`

### Se não tiver webhook:

#### A. Se está rodando localmente (seu computador):
```bash
# Abra um novo terminal e rode:
docker exec felix-evolution-1 curl -X POST \
  http://localhost:8080/webhook/set/agente-csc \
  -H "apikey: felix123" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "http://felix:3000/webhook/message",
    "events": ["MESSAGES_UPSERT"]
  }'
```

#### B. Se está em produção (servidor na nuvem):
```bash
# Troque "http://seu-servidor.com.br" pelo seu domínio real
curl -X POST http://localhost:8080/webhook/set/agente-csc \
  -H "apikey: felix123" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "http://seu-servidor.com.br:3000/webhook/message",
    "events": ["MESSAGES_UPSERT"]
  }'
```

### Verificar se está sendo chamado:
```bash
# Em outro terminal, rode:
docker logs -f felix | grep "Mensagem recebida"

# Envie uma mensagem para o número
# Deverá aparecer nos logs
```

---

## 📊 PROBLEMA: "Quero ver estatísticas/perguntas não respondidas"

### Ver estatísticas:
```bash
curl http://localhost:3000/admin/stats
```

### Ver perguntas que ninguém respondeu:
```bash
curl http://localhost:3000/admin/unknown-questions
```

### Marcar pergunta como revisada (após adicionar ao FAQ):
```bash
curl -X PATCH http://localhost:3000/admin/unknown-questions/{question_id}/mark-reviewed
```

---

## 🔧 PROBLEMA: "Quero adicionar novas respostas ao FAQ"

### 1. Edite o arquivo:
```bash
nano data/faq.json
```

### 2. Adicione um novo item:
```json
{
  "id": "cat_999",
  "category": "Sua Categoria",
  "question": "Sua pergunta?",
  "answer": "Sua resposta completa...",
  "keywords": ["palavra-chave1", "palavra-chave2"],
  "variations": ["Como você diria de outro jeito?"]
}
```

### 3. Reindexe o ChromaDB:
```bash
docker exec felix python -m app.utils.faq_loader
```

### 4. Teste:
```bash
curl -X POST "http://localhost:3000/admin/test-message?phone=5511999999999&message=sua pergunta aqui"
```

---

## 🚀 PROBLEMA: "Quero colocar em produção 24/7"

### Opção A: Railway (mais fácil)

#### 1. Crie conta em railway.app

#### 2. Instale a CLI:
```bash
npm install -g @railway/cli
railway login
```

#### 3. Deploy:
```bash
cd seu-projeto
railway init
railway up
```

#### 4. Configure as variáveis de ambiente:
- `ANTHROPIC_API_KEY` - sua chave de API do Claude
- `EVOLUTION_API_KEY` - configure como "felix123"

#### 5. Obtenha a URL pública e configure o webhook:
```bash
# Sua URL será algo como: https://agente-csc-prod.railway.app

curl -X POST http://localhost:8080/webhook/set/agente-csc \
  -H "apikey: felix123" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://agente-csc-prod.railway.app/webhook/message",
    "events": ["MESSAGES_UPSERT"]
  }'
```

### Opção B: Seu computador 24/7

#### 1. Configure o modem (port forwarding):
- Entre em 192.168.1.1 (ou 192.168.0.1)
- Ative port forwarding para:
  - Porta 3000 (FastAPI) → seu computador
  - Porta 8080 (Evolution) → seu computador

#### 2. Use DDNS (porque seu IP muda):
- Considere usar No-IP ou similar

#### 3. Inicie o Docker:
```bash
docker-compose up -d
```

#### 4. Configure o webhook:
```bash
curl -X POST http://localhost:8080/webhook/set/agente-csc \
  -H "apikey: felix123" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "http://seu-ip-ou-dominio.ddns.net:3000/webhook/message",
    "events": ["MESSAGES_UPSERT"]
  }'
```

---

## 📞 PROBLEMA: "Quero receber notificação quando há escalada"

### 1. Configure no .env:
```bash
HUMAN_ESCALATION_PHONE=5511987654321
```

### 2. Restart:
```bash
docker-compose restart felix
```

### 3. Agora quando houver escalada, você receberá uma mensagem nesse número

---

## 🧪 TESTANDO TUDO (Checklist final)

```bash
# 1. Verificar Docker
docker ps | grep -E "felix|evolution|postgres|redis"

# 2. Verificar API
curl http://localhost:3000/health

# 3. Verificar Evolution
docker exec felix-evolution-1 curl -s http://localhost:8080/instance/fetchInstances \
    -H "apikey: felix123" | jq '.[] | .instanceName, .status'

# 4. Testar pipeline
curl -X POST "http://localhost:3000/admin/test-message?phone=5511999999999&message=oi"

# 5. Ver estatísticas
curl http://localhost:3000/admin/stats

# 6. Enviar mensagem real e verificar logs
docker logs -f felix | grep "Mensagem recebida\|Mensagem enviada\|Erro"
```

---

## ☎️ Precisa de ajuda?

Se nada funcionar, colete essas informações:

```bash
# Salvar logs
docker logs felix > logs_felix.txt 2>&1
docker logs felix-evolution-1 > logs_evolution.txt 2>&1

# Salvar status
docker ps > docker_status.txt
curl http://localhost:3000/admin/stats > stats.txt 2>&1
```

E compartilhe os arquivos para análise.
