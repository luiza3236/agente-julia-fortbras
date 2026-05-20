"""
main.py — Ponto de entrada do servidor FastAPI.

Este arquivo:
1. Cria a aplicação FastAPI
2. Inicializa o banco de dados ao subir
3. Registra as rotas (webhook + admin)
4. Configura os logs
"""

import logging
import json
import httpx
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.database import engine, Base
from app.api.webhook import router as webhook_router


async def _load_contacts_cache():
    """
    Lê os contatos do container Evolution API para resolver LID → número real.
    """
    import subprocess
    from app.core.config import settings
    from app.services.whatsapp_service import register_contact

    contacts_path = f"/evolution/store/contacts/{settings.evolution_instance_name}"
    container = "felix-evolution-1"

    try:
        # Lista os arquivos de contato
        result = subprocess.run(
            ["docker", "exec", container, "ls", contacts_path],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode != 0:
            logger.warning("Não foi possível listar contatos do Docker.")
            return

        count = 0
        for filename in result.stdout.strip().split("\n"):
            if "@s.whatsapp.net.json" not in filename:
                continue
            # Lê o arquivo do contato
            r2 = subprocess.run(
                ["docker", "exec", container, "cat", f"{contacts_path}/{filename}"],
                capture_output=True, text=True, timeout=5
            )
            if r2.returncode != 0:
                continue
            try:
                contact = json.loads(r2.stdout)
                push_name = contact.get("pushName", "")
                jid = contact.get("id", "")
                if push_name and "@s.whatsapp.net" in jid:
                    phone = jid.replace("@s.whatsapp.net", "")
                    register_contact(push_name, phone)
                    count += 1
            except Exception:
                continue

        logger.info(f"Contatos pré-carregados do Docker: {count}")

    except Exception as e:
        logger.warning(f"Não foi possível pré-carregar contatos: {e}")

# Configuração de logs — aparece no terminal ao rodar o servidor
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Código que roda ao INICIAR e ao ENCERRAR o servidor.
    - Ao iniciar: cria as tabelas do banco se não existirem
    - Ao encerrar: loga mensagem de encerramento
    """
    # Inicialização
    logger.info("Inicializando servidor...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Banco de dados inicializado.")

    # Pré-carrega contatos da Evolution API para resolver LID → número real
    await _load_contacts_cache()

    yield  # Servidor rodando

    # Encerramento
    logger.info("Servidor encerrado.")


# Criação da aplicação
app = FastAPI(
    title="Agente IA CSC - Fortbras WhatsApp",
    description=(
        "Agente de atendimento automático via WhatsApp para o CSC da Fortbras. "
        "Responde perguntas sobre Crédito, Facilities, Compras, Telecom e Finanças."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",    # Documentação em http://localhost:3000/docs
    redoc_url="/redoc",
)

# CORS — necessário se você adicionar um frontend no futuro
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registra todas as rotas (webhook + admin)
app.include_router(webhook_router)


@app.get("/", tags=["Sistema"])
async def health_check():
    """
    Endpoint de verificação de saúde.
    Usado por Railway/Render para saber se o servidor está vivo.
    """
    return {
        "status": "online",
        "service": "Agente IA CSC Fortbras",
        "version": "1.0.0",
    }


@app.get("/health", tags=["Sistema"])
async def health():
    """Alias de health check para compatibilidade com monitoramento."""
    return {"status": "ok"}
