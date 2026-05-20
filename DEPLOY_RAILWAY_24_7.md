# 🚀 Deploy do Agente Júlia no Railway (24/7)

**Objetivo:** Colocar o agente rodando 24/7 em um servidor na nuvem, sem precisar do seu computador ligado.

**Tempo estimado:** 30 minutos

---

## ✅ PRÉ-REQUISITOS

1. **Conta GitHub** (gratuita em github.com)
2. **Chave de API do Claude** (você já tem)
3. **Conta Railway** (gratuita em railway.app)

---

## 📋 PASSO 1: Criar repositório GitHub

### 1.1 - Abra https://github.com/new

### 1.2 - Preencha assim:

| Campo | Valor |
|-------|-------|
| Repository name | `agente-julia-fortbras` |
| Description | `Agente IA Júlia - Atendimento automático Fortbras` |
| Public/Private | **Public** |
| Initialize with README | ✅ Marque |

### 1.3 - Clique em "Create repository"

---

## 🔧 PASSO 2: Fazer upload do seu código

### 2.1 - Abra seu terminal e navigate para o projeto:

```bash
cd C:\felix
```

### 2.2 - Inicialize o Git (se não tiver feito):

```bash
git init
git add .
git commit -m "Initial commit: Agente Júlia Fortbras"
```

### 2.3 - Conecte ao repositório do GitHub:

Copie e cola (mude YOUR_USERNAME para seu usuário GitHub):

```bash
git remote add origin https://github.com/YOUR_USERNAME/agente-julia-fortbras.git
git branch -M main
git push -u origin main
```

Se pedir login:
- Digite seu **usuário GitHub**
- Digite seu **token de acesso** (não a senha - crie em Settings > Developer settings > Personal access tokens)

---

## 🚀 PASSO 3: Deploy no Railway

### 3.1 - Abra https://railway.app

### 3.2 - Clique em "Sign Up" (use GitHub para logar)

### 3.3 - Autorize o Railway a acessar seu GitHub

### 3.4 - Clique em "Create a new project"

### 3.5 - Selecione "Deploy from GitHub repo"

### 3.6 - Procure e selecione seu repositório:
```
agente-julia-fortbras
```

### 3.7 - Clique em "Deploy"

O Railway vai:
- 📥 Baixar seu código do GitHub
- 🔨 Fazer build (compilar) do Docker
- 🚀 Fazer deploy automático
- 🌐 Gerar uma URL pública

Isso leva 3-5 minutos...

---

## ⚙️ PASSO 4: Configurar variáveis de ambiente

Após o deploy, você precisa configurar as chaves secretas.

### 4.1 - No painel do Railway:

1. Clique no seu projeto
2. Abra a aba **"Variables"**
3. Clique em **"Add Variable"**

### 4.2 - Adicione estas variáveis:

**Variável 1:**
```
ANTHROPIC_API_KEY = sk-...
```
(Cole sua chave de API do Claude)

**Variável 2:**
```
EVOLUTION_API_URL = http://evolution:8080
```

**Variável 3:**
```
EVOLUTION_API_KEY = felix123
```

**Variável 4:**
```
EVOLUTION_INSTANCE_NAME = agente-csc
```

**Variável 5 (opcional - para escalada):**
```
HUMAN_ESCALATION_PHONE = 5511999999999
```
(Seu número de WhatsApp)

### 4.3 - Clique em "Save"

---

## 📍 PASSO 5: Configurar o webhook

### 5.1 - Obtenha a URL pública do seu agente

No painel do Railway:
1. Abra seu projeto
2. Procure por um domínio tipo: `agente-julia-fortbras-production.railway.app`
3. **Copie essa URL**

### 5.2 - Configure o webhook no Evolution

No seu computador local (onde Evolution está rodando):

```bash
# Para contato local (seu computador):
curl -X POST http://localhost:8080/webhook/set/agente-csc \
  -H "apikey: felix123" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://agente-julia-fortbras-production.railway.app/webhook/message",
    "events": ["MESSAGES_UPSERT"]
  }'
```

**Resposta esperada:**
```json
{"status":"ok"}
```

---

## ✅ PASSO 6: Verificar se está funcionando

### 6.1 - Teste a saúde do servidor:

```bash
curl https://agente-julia-fortbras-production.railway.app/health
```

Resposta esperada:
```json
{"status":"ok"}
```

### 6.2 - Teste o pipeline:

```bash
curl -X POST "https://agente-julia-fortbras-production.railway.app/admin/test-message?phone=5511999999999&message=oi"
```

Deve retornar a mensagem de boas-vindas da Júlia.

### 6.3 - Teste real do WhatsApp:

Envie uma mensagem para o número conectado ao Evolution.

O agente deve responder com:
```
Olá! 👋 Me chamo Júlia, sua Assistente Virtual da Fortbras.
...
```

---

## 🔄 PASSO 7: Manter o Evolution rodando localmente (IMPORTANTE)

⚠️ **O Railway roda apenas a parte FastAPI (seu agente).** O Evolution API ainda precisa rodar no seu computador.

### Por quê?

O Evolution precisa estar conectado ao WhatsApp via seu número. Ele atua como "gateway" entre WhatsApp e seu agente.

Arquitetura:
```
Pessoa no WhatsApp
    ↓
Evolution (local no seu computador)
    ↓
Agente Júlia (Railway - nuvem)
    ↓
Claude API
    ↓
Resposta volta
```

### Como manter Evolution rodando:

**Opção A: Deixar seu computador ligado 24/7**
```bash
docker-compose up -d
```
Só o Evolution roda localmente. FastAPI/Júlia roda no Railway.

**Opção B: Mover também para nuvem (avançado)**
Isso requer configurar um PostgreSQL e Redis adicionais na nuvem.
(Não recomendado para começar)

---

## 📊 MONITORAMENTO

### Ver logs do seu agente:

No painel do Railway:
1. Abra seu projeto
2. Clique em "Deployments"
3. Clique na última versão
4. Abra a aba "Logs"

Você verá em tempo real:
```
[phone] Mensagem recebida
[phone] Buscando FAQ
[phone] Claude respondeu
[phone] Mensagem enviada
```

---

## 🆘 TROUBLESHOOTING

### Problema: "Deployment failed"

**Solução:**
1. Verifique se seu `Dockerfile` está na raiz do projeto
2. Verifique se `requirements.txt` tem todas as dependências
3. Clique em "Redeploy" no Railway

### Problema: "Agente não está respondendo"

**Verificar:**
1. Webhook configurado corretamente? → `curl http://localhost:8080/webhook/fetchSaved/agente-csc`
2. Evolution ainda está rodando? → `docker ps | grep evolution`
3. Agente está online? → `curl https://agente-julia-fortbras-production.railway.app/health`

### Problema: "Erro de API key"

**Verificar:**
1. Sua chave de API está na variável `ANTHROPIC_API_KEY` no Railway?
2. A chave está válida? (não expirou)

---

## 💰 CUSTO

| Serviço | Preço |
|---------|-------|
| Railway (FastAPI) | **Gratuito** até $5/mês |
| Evolution (local) | Gratuito |
| Claude API | Pague conforme uso (~$0.01 por mensagem) |

---

## ✨ Parabéns! 🎉

Se chegou aqui e tudo funciona:

- ✅ Agente Júlia roda 24/7 no Railway
- ✅ Seu computador pode desligar
- ✅ Mensagens chegam automaticamente
- ✅ Evolution roda localmente como "gateway"
- ✅ Tudo pronto para produção!

---

## 📞 PRÓXIMOS PASSOS

1. **Melhorar o FAQ:** Adicione mais perguntas em `data/faq.json`
2. **Monitorar:** Veja perguntas não respondidas em `/admin/unknown-questions`
3. **Escalar:** Notifique um atendente quando há dúvidas
4. **Analytics:** Acompanhe estatísticas em `/admin/stats`

---

## 🚀 Resumo Rápido

```bash
# 1. Criar repo GitHub
# 2. Fazer upload do código
git init && git add . && git commit -m "Initial" && git push

# 3. Deploy no Railway (pela UI)

# 4. Configurar webhook
curl -X POST http://localhost:8080/webhook/set/agente-csc \
  -H "apikey: felix123" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://seu-dominio-railway.app/webhook/message", "events": ["MESSAGES_UPSERT"]}'

# 5. Pronto! Agente rodando 24/7 ✅
```
