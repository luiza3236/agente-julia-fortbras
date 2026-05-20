# Diagnóstico: Por que o agente só funciona com Docker ativo e a conexão WhatsApp cai

## Problema 1: Por que o agente só funciona com o computador ligado com Docker?

### Raiz do problema: Arquitetura baseada em **servidor sempre ativo**

Sua aplicação funciona assim:

```
Pessoa no WhatsApp → Evolution API (Docker) → FastAPI (seu servidor Python) → Claude API → Resposta volta
```

**Cada componente precisa estar rodando 24/7:**

1. **Evolution API** (container Docker)
   - É um servidor Node.js que se conecta ao WhatsApp via Baileys
   - Mantém a sessão WhatsApp aberta
   - Recebe mensagens e repassa para seu servidor Python

2. **PostgreSQL** (container Docker)
   - Banco de dados do Evolution API
   - Sem ele, Evolution não consegue salvar dados de sessão

3. **Redis** (container Docker)
   - Cache do Evolution API
   - Sem ele, Evolution não consegue manter estado entre requisições

4. **FastAPI seu servidor Python** (container Docker ou local)
   - Recebe os webhooks do Evolution
   - Processa a mensagem (busca FAQ, chama Claude, etc)
   - Envia resposta de volta via Evolution

**Quando você desliga o computador:**
- Docker para
- Todos os containers viram abaixo
- A sessão WhatsApp do Evolution fecha
- Ninguém consegue mais enviar mensagens para esse número

---

## Problema 2: Por que a conexão WhatsApp cai constantemente?

### Causas possíveis (em ordem de probabilidade):

#### 🔴 **1. Evolution API perdendo a sessão (MAIS COMUM)**
Sintomas: "Conexão desconectada" no painel do Evolution
```
Possíveis motivos:
- Evolution API reinicia por erro ou timeout
- PostgreSQL desconecta do Evolution
- Redis fica offline
- Versão do WhatsApp muda e Baileys fica desatualizado
- Excesso de requisições sobrecarrega Evolution
```

**Verificar:** Acesse `http://localhost:8080` e procure pela instância `agente-csc`. Está verde ou vermelha?

#### 🟡 **2. Problema na comunicação Evolution ↔ FastAPI**
```python
# webhook.py linha 118-119
background_tasks.add_task(
    _handle_incoming_message, phone, message_text, None, push_name, message_key
)
```
Se a resposta demorar muito ou falhar silenciosamente, a mensagem não chega.

Sintomas: Mensagem recebida mas sem resposta.

#### 🟡 **3. Erro na integração com Claude API**
No arquivo `ai_pipeline.py` linha 173, se Claude falhar:
```python
except Exception as e:
    logger.error(f"[{phone}] Erro ao chamar Claude: {e}")
    # Envia mensagem genérica de erro
```

#### 🟡 **4. Webhook não configurado**
Se o Evolution não souber para onde enviar as mensagens, elas são perdidas.

Você precisa executar:
```bash
curl -X POST http://localhost:8080/webhook/set/agente-csc \
  -H "apikey: felix123" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "http://SEU_IP:3000/webhook/message",
    "events": ["MESSAGES_UPSERT"]
  }'
```

---

## Problema 3: Por que as pessoas que mandam mensagem não são respondidas?

### Checklist de diagnóstico (em ordem):

#### ✅ **Passo 1: Verificar se Evolution está conectado**
```bash
docker logs felix-evolution-1 | tail -50
```
Procure por:
- `QR code generated` → precisa escanear de novo
- `Connection opened` → está conectado ✅
- Erros de banco de dados

#### ✅ **Passo 2: Verificar se FastAPI está recebendo as mensagens**
```bash
docker logs felix-1 | tail -50
```
Procure por:
```
Mensagem recebida de 5511999999999: 'texto da mensagem'
```

Se NÃO aparecer:
- Webhook não está configurado
- IP do seu servidor está errado no webhook
- Evolution não consegue alcançar seu FastAPI

#### ✅ **Passo 3: Verificar se Claude está respondendo**
Mesmo nos logs, procure por:
```
Buscando FAQ para: 'texto da mensagem'
Melhor score FAQ: 0.82
```

Se aparecer `Erro ao chamar Claude`, o problema é:
- Chave de API inválida
- Timeout na chamada
- Erro na formatação do prompt

#### ✅ **Passo 4: Verificar se a mensagem está sendo enviada de volta**
Procure por:
```
Mensagem enviada com sucesso para 5511999999999
```

Se NÃO aparecer, Evolution não conseguiu entregar.

#### ✅ **Passo 5: Usar endpoint de teste (sem WhatsApp)**
```bash
curl -X POST "http://localhost:3000/admin/test-message?phone=5511999999999&message=oi"
```

Se funcionar no teste mas não no WhatsApp real → problema é Evolution ou webhook.

---

## Solução: Como colocar o agente em PRODUÇÃO (24/7)?

### Opção A: Usar servidor na nuvem (RECOMENDADO)

**Plataformas:**
- **Railway** (mais fácil)
- **Render**
- **Heroku** (agora pago)
- **DigitalOcean**
- **AWS** ou **Google Cloud**

**Como funciona:**
1. Você coloca seu código no GitHub
2. A plataforma roda seu Docker automaticamente
3. Servidor fica 24/7 ligado
4. Seu computador pode desligar que continua funcionando

**Arquivo necessário:** Você já tem `Dockerfile` ✅ e `docker-compose.yml` ✅

**Próximos passos (se usar Railway):**
```bash
npm install -g @railway/cli
railway login
railway init
railway up
```

### Opção B: Rodar Docker no seu computador 24/7

Você precisa:
- Computador ligado sempre
- Conexão de internet estável
- Configurar seu modem para port forwarding (portas 3000 e 8080)
- Usar DDNS (porque seu IP muda) ou IP fixo

**Não é recomendado** porque:
- Faz muito barulho
- Consome eletricidade
- Se cair internet, agente morre
- Se reiniciar Windows, agente morre

---

## Checklist de Verificação Rápida

```bash
# 1. Docker está rodando?
docker ps

# 2. Todos os containers estão online?
docker ps | grep "felix\|evolution\|postgres\|redis"

# 3. Evolution consegue conectar ao WhatsApp?
docker logs felix-evolution-1 | grep -i "connection\|qr\|baileys"

# 4. FastAPI está escutando?
curl http://localhost:3000/health

# 5. ChromaDB tem FAQs indexados?
curl http://localhost:3000/admin/stats

# 6. Webhook está configurado?
curl -X GET "http://localhost:8080/chat/findWebhooks/agente-csc" \
  -H "apikey: felix123"
```

---

## Próximas ações recomendadas

1. **Identificar o problema específico:** Execute o checklist acima
2. **Migrar para produção:** Use Railway ou similar
3. **Melhorar resiliência:** Adicionar retry logic na Evolution API
4. **Monitoramento:** Adicionar alertas quando Evolution desconecta

Quer que eu ajude com alguma dessas etapas?
