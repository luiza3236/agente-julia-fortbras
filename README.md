# Agente IA CSC — Fortbras WhatsApp

Agente de atendimento automático via WhatsApp para o CSC da Fortbras.
Responde perguntas sobre Crédito e Cobrança, Facilities, Compras, Telecom e Finanças.

---

## Pré-requisitos

- Python 3.11 ou superior
- Docker (para Evolution API)
- Chave de API do Claude: https://console.anthropic.com/

---

## Configuração inicial (passo a passo)

### 1. Criar e ativar ambiente virtual

```bash
cd agente-csc-whatsapp
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 2. Instalar dependências

```bash
pip install -r requirements.txt
```

> Na primeira vez, o modelo de embeddings (~420MB) será baixado automaticamente.

### 3. Configurar variáveis de ambiente

```bash
# Copie o arquivo de exemplo
copy .env.example .env   # Windows
cp .env.example .env     # Linux/Mac

# Edite o .env e preencha:
# - ANTHROPIC_API_KEY (obtenha em console.anthropic.com)
# - EVOLUTION_API_KEY
# - HUMAN_ESCALATION_PHONE
```

### 4. Indexar o FAQ no ChromaDB

```bash
python -m app.utils.faq_loader
```

Saída esperada:
```
FAQ carregado: 38 itens encontrados.
Indexando no ChromaDB...
Concluido! Total de itens no ChromaDB: 38

Teste de busca semantica:
  'como pedir chip' → 'Como solicito um chip corporativo?' (score: 0.91)
  'cliente com credito bloqueado' → 'O cliente está inadimplente...' (score: 0.88)
  'carro com multa' → 'Recebi uma multa, o que eu faço?' (score: 0.93)
```

### 5. Iniciar o servidor

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 3000
```

Acesse a documentação em: http://localhost:3000/docs

---

## Conectar ao WhatsApp (Evolution API)

### Instalar via Docker

```bash
docker run -d \
  --name evolution-api \
  -p 8080:8080 \
  -e AUTHENTICATION_API_KEY=SUA_CHAVE_AQUI \
  atendai/evolution-api:latest
```

### Criar instância e escanear QR Code

Acesse http://localhost:8080 e:
1. Crie uma instância com nome `agente-csc`
2. Escaneie o QR Code com o WhatsApp do número desejado

### Configurar webhook

```bash
curl -X POST http://localhost:8080/webhook/set/agente-csc \
  -H "apikey: SUA_CHAVE_AQUI" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "http://SEU_IP:3000/webhook/message",
    "events": ["MESSAGES_UPSERT"]
  }'
```

---

## Testar sem WhatsApp

Use o endpoint de teste no Swagger (http://localhost:3000/docs):

```
POST /admin/test-message?phone=5511999999999&message=como solicitar chip corporativo
```

---

## Painel de administração

| Endpoint | Descrição |
|---|---|
| `GET /admin/stats` | Estatísticas gerais (conversas, mensagens, escaladas) |
| `GET /admin/unknown-questions` | Perguntas que o agente não soube responder |
| `PATCH /admin/unknown-questions/{id}/mark-reviewed` | Marca pergunta como revisada |
| `POST /admin/test-message` | Testa o pipeline sem WhatsApp |

---

## Adicionar novas perguntas ao FAQ

1. Edite `data/faq.json` adicionando um novo item:

```json
{
  "id": "cat_010",
  "category": "Categoria",
  "question": "Pergunta nova?",
  "answer": "Resposta completa...",
  "keywords": ["palavra1", "palavra2"],
  "variations": ["como dizer de outra forma", "outra variação"]
}
```

2. Reindexe o ChromaDB:

```bash
python -m app.utils.faq_loader
```

3. Pronto! O agente já responde a nova pergunta.

---

## Estrutura do projeto

```
agente-csc-whatsapp/
├── app/
│   ├── main.py                  # Ponto de entrada FastAPI
│   ├── api/webhook.py           # Endpoints (webhook + admin)
│   ├── core/
│   │   ├── config.py            # Configurações (.env)
│   │   └── database.py          # Conexão SQLite
│   ├── models/conversation.py   # Tabelas do banco
│   ├── services/
│   │   ├── ai_pipeline.py       # Lógica principal do agente
│   │   ├── vector_store.py      # ChromaDB (busca semântica)
│   │   ├── claude_service.py    # Integração Claude API
│   │   ├── context_service.py   # Histórico de conversas
│   │   └── whatsapp_service.py  # Envio via Evolution API
│   └── utils/faq_loader.py      # Indexa FAQ no ChromaDB
├── data/
│   ├── faq.json                 # Base de conhecimento (edite aqui)
│   └── chroma_db/               # Banco vetorial (gerado automaticamente)
├── tests/test_pipeline.py
├── .env.example
├── Dockerfile
└── requirements.txt
```

---

## Thresholds de confiança

Configurados no `.env`:

| Score | Estratégia |
|---|---|
| >= 0.82 | Responde direto com o FAQ como base |
| 0.55 a 0.82 | Claude usa múltiplos FAQs como contexto |
| < 0.55 | Escala para humano + registra pergunta |

Ajuste `SIMILARITY_THRESHOLD_HIGH` e `SIMILARITY_THRESHOLD_LOW` conforme necessário.
