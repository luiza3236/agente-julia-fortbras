# 🚀 GUIA PRÁTICO: Deixar o Agente Funcionando - PASSO A PASSO

Você tem Docker rodando ✅, agora precisa conectar ao WhatsApp.

---

## PASSO 1️⃣: Abrir o Painel Evolution API (2 minutos)

### 1. Abra seu navegador
Acesse: **http://localhost:8080**

Vai aparecer a interface do Evolution API (algo como a imagem abaixo):

```
┌─────────────────────────────────────────┐
│         EVOLUTION API                   │
├─────────────────────────────────────────┤
│                                         │
│  Instâncias:                            │
│  ┌────────────────────────────────────┐ │
│  │ (vazio ou lista de instâncias)     │ │
│  └────────────────────────────────────┘ │
│                                         │
│  [+ Criar Instância] ou [New Instance] │
│                                         │
└─────────────────────────────────────────┘
```

### 2. Se estiver em português
Procure por: **"Criar Instância"** ou **"Nova Instância"**

Se estiver em inglês:
Procure por: **"Create Instance"** ou **"New Instance"**

### 3. Clique no botão

---

## PASSO 2️⃣: Preencher os dados da instância (1 minuto)

Vai abrir um formulário. Preencha **EXATAMENTE** assim:

```
┌──────────────────────────────────────────────┐
│        CRIAR NOVA INSTÂNCIA                  │
├──────────────────────────────────────────────┤
│                                              │
│  Instance Name (or Nome da Instância):       │
│  ┌─────────────────────────────────────┐     │
│  │ agente-csc                          │     │  ← IMPORTANTE: exato
│  └─────────────────────────────────────┘     │
│                                              │
│  Webhook URL (opcional):                    │
│  ┌─────────────────────────────────────┐     │
│  │ http://localhost:3000/webhook/message     │  ← copie assim
│  └─────────────────────────────────────┘     │
│                                              │
│  [Criar] ou [Create]                        │
│                                              │
└──────────────────────────────────────────────┘
```

**Valores exatos:**

| Campo | Valor | Copiar |
|-------|-------|--------|
| Instance Name | `agente-csc` | `agente-csc` |
| Webhook URL | `http://localhost:3000/webhook/message` | `http://localhost:3000/webhook/message` |

### ⚠️ IMPORTANTE
- **Nome da instância:** DEVE ser `agente-csc` (minúsculo, com hífen)
- **Webhook:** DEVE ser `http://localhost:3000/webhook/message`

Se errar, delete e crie novamente.

---

## PASSO 3️⃣: Escanear QR Code (5 minutos)

Após clicar em "Criar", vai aparecer na tela um **CÓDIGO QR** preto e branco.

### No seu celular (qualquer número):
1. Abra o **WhatsApp**
2. Vá em **Configurações** (engrenagem no canto)
3. Procure por **"Aparelhos conectados"** ou **"Linked devices"**
4. Clique em **"Conectar um aparelho"** ou **"Link a device"**
5. **Aponte a câmera para o QR Code** na tela do computador
6. Escaneie
7. Aguarde 10-20 segundos enquanto sincroniza

### ✅ Quando funcionar
A instância na tela do Evolution vai mudar de:
- 🔴 **Vermelha/Desconectada** → 
- 🟢 **Verde/Conectada** (Connected/Online)

Se ficar verde = **SUCESSO** ✅

---

## PASSO 4️⃣: Testar se está funcionando (2 minutos)

Abra outro terminal e rode:

```bash
# Verificar se instância está criada e conectada
docker exec felix-evolution-1 curl -s http://localhost:8080/instance/fetchInstances \
    -H "apikey: felix123" | grep -o 'agente-csc\|status'
```

Resposta esperada:
```
agente-csc
status
```

Se não aparecer nada:
- ❌ Instância não foi criada
- Volte ao PASSO 1️⃣

---

## PASSO 5️⃣: Enviar primeira mensagem (1 minuto)

Agora você pode **enviar uma mensagem de teste** para o número WhatsApp conectado.

### Teste 1: Sem WhatsApp (seguro)
```bash
curl -X POST "http://localhost:3000/admin/test-message?phone=5511999999999&message=oi"
```

Resposta esperada:
```json
{
  "phone": "5511999999999",
  "input": "oi",
  "response": "Bem vindo ao atendimento eletrônico do CSC da Fortbras..."
}
```

### Teste 2: Com WhatsApp Real
1. **Pegue o número** do celular onde você escaneou o QR Code
2. **Envie uma mensagem** para esse número (de outro celular/número)
3. O agente deve responder em 5-10 segundos

Exemplo:
```
Você: "Oi"
Agente: "Bem vindo ao atendimento eletrônico do CSC da Fortbras..."
```

---

## ✅ CONCLUSÃO

Se chegou aqui com tudo funcionando:

- ✅ Docker está rodando
- ✅ FastAPI respondendo
- ✅ Evolution conectado ao WhatsApp
- ✅ Agente respondendo mensagens

**Pronto! Seu agente está funcionando!** 🎉

---

## 🐛 SE ALGO DER ERRADO

### Instância não aparece no Evolution
```bash
# Verificar logs
docker logs felix-evolution-1 | tail -50
```

### Instância aparece mas fica vermelha (desconectada)
1. Clique em "Restart" no Evolution
2. Escaneie o QR Code novamente

### Agente recebe mensagem mas não responde
```bash
# Ver o que está acontecendo
docker logs felix | tail -50
```

Procure por:
- `Erro ao chamar Claude` → problema com API do Claude
- `Timeout` → Evolution está lento
- Nada sobre a mensagem → webhook não configurado

### Dúvidas?
Volte para **SOLUCOES_RAPIDAS.md** e procure o seu problema específico.

---

## 📞 Checklist Final

- [ ] Instância 'agente-csc' criada ✅
- [ ] Instância mostra verde/conectada ✅
- [ ] QR Code foi escaneado ✅
- [ ] Teste de pipeline respondeu ✅
- [ ] Mensagem real foi respondida ✅

Se tudo marcar = **SUCESSO** 🎉
