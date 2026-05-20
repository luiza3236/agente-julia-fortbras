#!/bin/bash

# Script de diagnóstico do Agente CSC Felix
# Execute: bash diagnostico.sh

set -e

echo "╔════════════════════════════════════════════════════════════╗"
echo "║       DIAGNÓSTICO: Agente CSC Felix - WhatsApp            ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Cores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

check_mark="✅"
cross_mark="❌"
warning_mark="⚠️"

# Função para testar comando
test_command() {
    local name=$1
    local cmd=$2

    echo -n "Testando $name... "
    if eval "$cmd" > /dev/null 2>&1; then
        echo -e "${GREEN}${check_mark} OK${NC}"
        return 0
    else
        echo -e "${RED}${cross_mark} FALHOU${NC}"
        return 1
    fi
}

# ==== 1. VERIFICAR DOCKER ====
echo -e "${BLUE}[1/5] Verificando Docker...${NC}"
test_command "Docker" "docker --version" || {
    echo -e "${RED}Docker não está instalado ou não está rodando.${NC}"
    exit 1
}

# ==== 2. VERIFICAR CONTAINERS ====
echo ""
echo -e "${BLUE}[2/5] Verificando Containers...${NC}"

containers=("felix" "felix-evolution-1" "postgres" "redis")
all_running=true

for container in "${containers[@]}"; do
    # Tenta ambos os nomes (com e sem -1)
    if docker ps | grep -q "$container"; then
        echo -e "${GREEN}${check_mark} ${container} está online${NC}"
    else
        echo -e "${YELLOW}${warning_mark} ${container} NÃO está online${NC}"
        all_running=false
    fi
done

if [ "$all_running" = false ]; then
    echo ""
    echo -e "${YELLOW}Alguns containers não estão rodando. Tente:${NC}"
    echo "  docker-compose up -d"
    echo ""
fi

# ==== 3. VERIFICAR CONECTIVIDADE ====
echo ""
echo -e "${BLUE}[3/5] Verificando Conectividade...${NC}"

# FastAPI
echo -n "FastAPI (localhost:3000)... "
if curl -s http://localhost:3000/health > /dev/null 2>&1; then
    echo -e "${GREEN}${check_mark}${NC}"
else
    echo -e "${RED}${cross_mark}${NC}"
fi

# Evolution API
echo -n "Evolution API (localhost:8080)... "
if curl -s http://localhost:8080 > /dev/null 2>&1; then
    echo -e "${GREEN}${check_mark}${NC}"
else
    echo -e "${RED}${cross_mark}${NC}"
fi

# ==== 4. VERIFICAR ESTADO DO EVOLUTION ====
echo ""
echo -e "${BLUE}[4/5] Verificando Estado da Instância Evolution...${NC}"

echo ""
echo "Procurando por instância 'agente-csc'..."
instance_info=$(docker exec -it felix-evolution-1 curl -s http://localhost:8080/instance/fetchInstances \
    -H "apikey: felix123" 2>/dev/null || echo "")

if echo "$instance_info" | grep -q "agente-csc"; then
    echo -e "${GREEN}${check_mark} Instância encontrada${NC}"

    # Tenta extrair status
    if echo "$instance_info" | grep -q '"status":"open"'; then
        echo -e "${GREEN}${check_mark} WhatsApp CONECTADO${NC}"
    elif echo "$instance_info" | grep -q '"status":"close"'; then
        echo -e "${RED}${cross_mark} WhatsApp DESCONECTADO - precisa escanear QR code${NC}"
    else
        echo -e "${YELLOW}${warning_mark} Status desconhecido${NC}"
    fi
else
    echo -e "${RED}${cross_mark} Instância 'agente-csc' não encontrada${NC}"
    echo ""
    echo "Verifique os logs:"
    echo "  docker logs felix-evolution-1 | tail -50"
fi

# ==== 5. TESTAR PIPELINE COMPLETO ====
echo ""
echo -e "${BLUE}[5/5] Testando Pipeline Completo...${NC}"

test_phone="5511999999999"
test_message="oi"

echo -n "Enviando mensagem de teste... "
response=$(curl -s -X POST "http://localhost:3000/admin/test-message?phone=${test_phone}&message=${test_message}" \
    -H "Content-Type: application/json" 2>/dev/null || echo "{}")

if echo "$response" | grep -q "response"; then
    echo -e "${GREEN}${check_mark}${NC}"
    echo ""
    echo "Resposta recebida:"
    echo "$response" | jq . 2>/dev/null || echo "$response"
else
    echo -e "${RED}${cross_mark}${NC}"
fi

# ==== RESUMO ====
echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║                      PRÓXIMAS AÇÕES                         ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo "1️⃣  Se FastAPI ou Evolution está offline:"
echo "    docker-compose up -d"
echo ""
echo "2️⃣  Se WhatsApp está desconectado:"
echo "    Acesse http://localhost:8080"
echo "    Crie/recrie a instância 'agente-csc'"
echo "    Escaneie o QR code com seu telefone"
echo ""
echo "3️⃣  Se o teste falhou:"
echo "    docker logs felix | tail -100"
echo "    docker logs felix-evolution-1 | tail -100"
echo ""
echo "4️⃣  Para configurar o webhook:"
echo "    curl -X POST http://localhost:8080/webhook/set/agente-csc \\"
echo "      -H \"apikey: felix123\" \\"
echo "      -H \"Content-Type: application/json\" \\"
echo "      -d '{\"url\": \"http://SEU_IP:3000/webhook/message\", \"events\": [\"MESSAGES_UPSERT\"]}'"
echo ""
