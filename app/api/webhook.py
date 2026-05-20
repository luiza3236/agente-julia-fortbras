"""
webhook.py — Endpoints da API.

Dois grupos de endpoints:
1. /webhook/message — recebe mensagens do Evolution API (entrada do agente)
2. /admin/* — painel de monitoramento e gestão (só você acessa)
"""

import logging
from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from pydantic import BaseModel
from typing import Optional, Any

from app.core.database import get_db
from app.services.ai_pipeline import process_message
from app.services.whatsapp_service import send_message
from app.models.conversation import Conversation, Message, UnknownQuestion

router = APIRouter()
logger = logging.getLogger(__name__)


# =============================================================================
# WEBHOOK — Entrada das mensagens
# =============================================================================

class WebhookPayload(BaseModel):
    """Estrutura do JSON enviado pela Evolution API."""
    event: str
    instance: str = ""
    data: Any  # pode ser dict ou list dependendo do evento


async def _handle_incoming_message(phone: str, message: str, db_session_factory, push_name: str = "", message_key: dict = None):
    """
    Processa uma mensagem e envia a resposta.
    Roda em background para não bloquear o webhook.
    message_key: chave da mensagem original — usado para responder contatos LID desconhecidos.
    """
    from app.core.database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        try:
            response = await process_message(phone, message, db)
            await send_message(phone, response, push_name=push_name, message_key=message_key)
        except Exception as e:
            logger.error(f"Erro fatal ao processar mensagem de {phone}: {e}", exc_info=True)
            try:
                await send_message(
                    phone,
                    "Desculpe, ocorreu um erro. Tente novamente ou entre em contato com o CSC.",
                    push_name=push_name,
                    message_key=message_key,
                )
            except Exception:
                pass


@router.post("/webhook/message/messages-upsert")
@router.post("/webhook/message/MESSAGES_UPSERT")
@router.post("/webhook/message")
async def receive_message(
    payload: WebhookPayload,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    Recebe notificações de novas mensagens da Evolution API.

    Por que responde 200 imediatamente?
    A Evolution API tem timeout curto. Se não responder rápido, ela reenvia.
    Processamos a mensagem em background para não bloquear.
    """

    # Filtra apenas mensagens recebidas (não enviadas pelo bot)
    # Aceita tanto via path /messages-upsert quanto via campo event no body
    if payload.event not in ("messages.upsert", "MESSAGES_UPSERT", ""):
        return {"status": "ignored", "reason": "event_not_handled"}

    data = payload.data

    # Ignora mensagens enviadas pelo próprio bot
    if data.get("key", {}).get("fromMe", False):
        return {"status": "ignored", "reason": "own_message"}

    # Extrai número do remetente
    remote_jid = data.get("key", {}).get("remoteJid", "")
    if "@g.us" in remote_jid:
        return {"status": "ignored", "reason": "group_message"}  # Ignora grupos

    # Log do payload completo para debug de LID
    if "@lid" in remote_jid:
        logger.info(f"Payload LID completo: {data}")

    # Para contatos @lid, manter o JID completo pois é o identificador correto
    if "@lid" in remote_jid:
        phone = remote_jid  # ex: 2788088086617@lid
    else:
        phone = remote_jid.replace("@s.whatsapp.net", "").replace("@c.us", "")

    # Extrai texto da mensagem (suporta texto simples e texto estendido)
    msg_data = data.get("message", {})
    message_text = (
        msg_data.get("conversation")
        or msg_data.get("extendedTextMessage", {}).get("text")
        or ""
    ).strip()

    if not phone or not message_text:
        return {"status": "ignored", "reason": "empty_message"}

    push_name = data.get("pushName", "")
    message_key = data.get("key", {})
    logger.info(f"Mensagem recebida de {phone}: '{message_text[:80]}'")

    # Processa em background
    background_tasks.add_task(
        _handle_incoming_message, phone, message_text, None, push_name, message_key
    )

    return {"status": "processing"}


@router.post("/webhook/message/contacts-update")
@router.post("/webhook/message/CONTACTS_UPDATE")
@router.post("/webhook/message/contacts-upsert")
@router.post("/webhook/message/CONTACTS_UPSERT")
@router.post("/webhook/message/chats-update")
@router.post("/webhook/message/CHATS_UPDATE")
@router.post("/webhook/message/chats-upsert")
@router.post("/webhook/message/CHATS_UPSERT")
async def contacts_update(payload: dict):
    """Recebe atualizações de contatos — mapeia LID para número real."""
    logger.info(f"CONTACTS PAYLOAD: {str(payload)[:500]}")

    from app.services.whatsapp_service import register_contact

    def process_contact(contact):
        jid = contact.get("id", "") or contact.get("remoteJid", "")
        push_name = contact.get("pushName", "") or contact.get("name", "")
        if "@s.whatsapp.net" in jid and push_name:
            register_contact(push_name, jid.replace("@s.whatsapp.net", ""))

    # Tenta diferentes estruturas de payload
    data = payload.get("data", payload)
    if isinstance(data, list):
        for item in data:
            process_contact(item)
    elif isinstance(data, dict):
        process_contact(data)

    return {"status": "ok"}


@router.post("/webhook/message/connection-update")
@router.post("/webhook/message/CONNECTION_UPDATE")
async def connection_update(payload: dict):
    """Recebe atualizações de conexão da Evolution API — apenas confirma recebimento."""
    return {"status": "ok"}


# =============================================================================
# ADMIN — Painel de monitoramento (proteja com senha em produção)
# =============================================================================

@router.get("/admin/unknown-questions")
async def list_unknown_questions(
    reviewed: Optional[bool] = False,
    db: AsyncSession = Depends(get_db),
):
    """
    Lista perguntas que o agente não soube responder.
    Acesse semanalmente para enriquecer o FAQ.

    Parâmetros:
    - reviewed=false (padrão): mostra apenas as não revisadas
    - reviewed=true: mostra as já revisadas
    """
    query = select(UnknownQuestion)
    if reviewed is not None:
        query = query.where(UnknownQuestion.reviewed == reviewed)
    query = query.order_by(UnknownQuestion.created_at.desc())

    result = await db.execute(query)
    questions = result.scalars().all()

    return {
        "total": len(questions),
        "questions": [
            {
                "id": q.id,
                "question": q.question,
                "phone": q.phone,
                "created_at": q.created_at.isoformat() if q.created_at else None,
                "reviewed": q.reviewed,
            }
            for q in questions
        ],
    }


@router.patch("/admin/unknown-questions/{question_id}/mark-reviewed")
async def mark_question_reviewed(
    question_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Marca uma pergunta como revisada (após adicionar ao FAQ).
    Use após incluir a resposta no faq.json e reindexar.
    """
    result = await db.execute(
        select(UnknownQuestion).where(UnknownQuestion.id == question_id)
    )
    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(status_code=404, detail="Pergunta não encontrada")

    question.reviewed = True
    await db.commit()

    return {"status": "marked_as_reviewed", "question_id": question_id}


@router.get("/admin/stats")
async def get_stats(db: AsyncSession = Depends(get_db)):
    """
    Estatísticas básicas do agente.
    Quantas conversas, mensagens, escaladas e perguntas pendentes.
    """
    from sqlalchemy import func

    total_conversations = await db.scalar(select(func.count(Conversation.id)))
    total_messages = await db.scalar(select(func.count(Message.id)))
    total_escalated = await db.scalar(
        select(func.count(Message.id)).where(Message.escalated == True)
    )
    total_unknown = await db.scalar(
        select(func.count(UnknownQuestion.id)).where(UnknownQuestion.reviewed == False)
    )

    return {
        "total_conversations": total_conversations,
        "total_messages": total_messages,
        "total_escalated_messages": total_escalated,
        "unknown_questions_pending_review": total_unknown,
    }


@router.post("/admin/test-message")
async def test_message(
    phone: str,
    message: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Testa o pipeline completo sem precisar do WhatsApp.
    Útil para desenvolvimento e validação.

    Exemplo: POST /admin/test-message?phone=5511999999999&message=como solicitar chip
    """
    response = await process_message(phone, message, db)
    return {
        "phone": phone,
        "input": message,
        "response": response,
    }
