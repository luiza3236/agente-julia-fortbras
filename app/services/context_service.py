"""
context_service.py — Gerencia o histórico e contexto das conversas.

Responsabilidades:
- Criar ou recuperar uma conversa ativa por número de telefone
- Carregar o histórico de mensagens anteriores
- Salvar mensagens novas no banco
- Registrar perguntas não respondidas para revisão
"""

import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.models.conversation import Conversation, Message, UnknownQuestion
from app.core.config import settings

logger = logging.getLogger(__name__)


async def get_or_create_conversation(phone: str, db: AsyncSession) -> Conversation:
    """
    Busca a conversa ativa do número ou cria uma nova.
    Um número pode ter múltiplas conversas ao longo do tempo.
    Apenas a mais recente com status 'active' é usada.
    """
    result = await db.execute(
        select(Conversation)
        .where(
            Conversation.phone == phone,
            Conversation.status == "active"
        )
        .order_by(Conversation.started_at.desc())
        .limit(1)
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        conversation = Conversation(phone=phone)
        db.add(conversation)
        await db.commit()
        await db.refresh(conversation)
        logger.info(f"Nova conversa criada para {phone}: {conversation.id}")
    else:
        logger.info(f"Conversa existente encontrada para {phone}: {conversation.id}")

    return conversation


async def get_conversation_history(conversation_id: str, db: AsyncSession) -> list[dict]:
    """
    Retorna as últimas N mensagens da conversa no formato do Claude.
    O histórico permite que o Claude entenda o contexto da conversa.
    """
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.timestamp.desc())
        .limit(settings.max_conversation_history)
    )
    messages = result.scalars().all()

    # Inverte para ordem cronológica (mais antiga primeiro)
    # e formata como esperado pela API do Claude
    return [
        {"role": msg.role, "content": msg.content}
        for msg in reversed(messages)
    ]


async def save_message(
    conversation_id: str,
    role: str,
    content: str,
    db: AsyncSession,
    intent_score: float = None,
    faq_matched: str = None,
    escalated: bool = False,
) -> Message:
    """
    Persiste uma mensagem no banco de dados.

    role: "user" para mensagens do cliente, "assistant" para respostas do agente
    intent_score: score de similaridade do ChromaDB (0.0 a 1.0)
    faq_matched: ID do FAQ que gerou a resposta (para auditoria)
    escalated: True quando a mensagem resultou em escalada para humano
    """
    message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        intent_score=intent_score,
        faq_matched=faq_matched,
        escalated=escalated,
    )
    db.add(message)
    await db.commit()
    await db.refresh(message)
    return message


async def register_unknown_question(question: str, phone: str, db: AsyncSession):
    """
    Salva perguntas que o agente não soube responder.
    Esses registros aparecem no painel /admin/unknown-questions
    para que você possa adicionar ao FAQ.
    """
    unknown = UnknownQuestion(question=question, phone=phone)
    db.add(unknown)
    await db.commit()
    logger.info(f"Pergunta desconhecida registrada para revisão: '{question[:60]}...'")


async def escalate_conversation(conversation_id: str, db: AsyncSession):
    """Marca a conversa como escalada para atendimento humano."""
    await db.execute(
        update(Conversation)
        .where(Conversation.id == conversation_id)
        .values(status="escalated")
    )
    await db.commit()
