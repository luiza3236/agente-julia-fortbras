"""
ai_pipeline.py — O cérebro do agente. Orquestra todo o fluxo de IA.

Este é o arquivo mais importante para entender COMO o agente decide.

FLUXO COMPLETO:
  1. Recebe mensagem do usuário
  2. Carrega histórico da conversa
  3. Busca FAQs similares no ChromaDB (busca semântica)
  4. Avalia o score de confiança
  5. Decide a estratégia:
     - Score alto (>= 0.82): responde com FAQ como contexto principal
     - Score médio (0.55 a 0.82): Claude usa múltiplos FAQs como base
     - Score baixo (< 0.55): escala para humano e registra pergunta
  6. Gera resposta via Claude (exceto no nível 3)
  7. Salva tudo no banco de dados
  8. Retorna resposta final
"""

import logging
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.vector_store import VectorStore
from app.services.claude_service import generate_response
from app.services.context_service import (
    get_or_create_conversation,
    get_conversation_history,
    save_message,
    register_unknown_question,
    escalate_conversation,
)
from app.core.config import settings

logger = logging.getLogger(__name__)

# Instância global do VectorStore — inicializada na primeira requisição (lazy)
_vector_store = None

def get_vector_store() -> VectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store

# Mensagem enviada quando o agente não tem confiança para responder
ESCALATION_MESSAGE = (
    "Olá! 👋 Essa pergunta ainda não foi mapeada em nossa base de conhecimento.\n\n"
    "Vamos encaminhar sua dúvida para um especialista do CSC, que entrará em contato em breve.\n\n"
    "Obrigado pela paciência! 🙏"
)

# Mensagem de boas-vindas — enviada SEMPRE na primeira mensagem de qualquer conversa
WELCOME_MESSAGE = (
    "Olá! 👋 Me chamo Júlia, sua Assistente Virtual da Fortbras.\n\n"
    "Estou aqui para ajudar com dúvidas sobre Crédito e Cobrança, Facilities, Compras, Telecom e Finanças.\n\n"
    "Como posso ajudá-lo?"
)


async def process_message(phone: str, user_message: str, db: AsyncSession) -> str:
    """
    Pipeline principal de processamento de mensagens.

    Args:
        phone: Número do cliente (ex: 5511999999999)
        user_message: Texto da mensagem recebida
        db: Sessão do banco de dados

    Returns:
        Texto da resposta a ser enviada ao cliente
    """

    # ─── PASSO 1: Contexto da conversa ───────────────────────────────────────
    conversation = await get_or_create_conversation(phone, db)
    history = await get_conversation_history(conversation.id, db)

    # ─── PASSO 2: Boas-vindas — obrigatório em TODA primeira mensagem ────────
    if len(history) == 0:
        await save_message(
            conversation_id=conversation.id,
            role="user",
            content=user_message,
            db=db,
        )
        await save_message(
            conversation_id=conversation.id,
            role="assistant",
            content=WELCOME_MESSAGE,
            db=db,
        )
        return WELCOME_MESSAGE

    # ─── PASSO 3: Busca semântica no FAQ ─────────────────────────────────────
    logger.info(f"[{phone}] Buscando FAQ para: '{user_message[:60]}'")
    faq_matches = get_vector_store().search(user_message, n_results=3)

    top_score = faq_matches[0]["similarity"] if faq_matches else 0.0
    logger.info(f"[{phone}] Melhor score FAQ: {top_score:.3f}")

    # ─── PASSO 4: Salva mensagem do usuário ──────────────────────────────────
    faq_matched_id = faq_matches[0]["id"] if faq_matches else None
    await save_message(
        conversation_id=conversation.id,
        role="user",
        content=user_message,
        db=db,
        intent_score=top_score,
        faq_matched=faq_matched_id,
    )

    # ─── PASSO 5: Decisão de estratégia ──────────────────────────────────────
    HIGH = settings.similarity_threshold_high
    LOW = settings.similarity_threshold_low

    if top_score >= HIGH:
        # NÍVEL 1: Alta confiança → passa apenas o melhor FAQ como contexto
        logger.info(f"[{phone}] Estratégia: FAQ direto (score {top_score:.2f} >= {HIGH})")
        context = faq_matches[:1]
        should_escalate = False

    elif top_score >= LOW:
        # NÍVEL 2: Confiança média → passa top 3 FAQs para Claude decidir
        logger.info(f"[{phone}] Estratégia: Claude com contexto múltiplo (score {top_score:.2f})")
        context = faq_matches[:3]
        should_escalate = False

    else:
        # NÍVEL 3: Baixa confiança → escala para humano
        logger.info(f"[{phone}] Estratégia: Escalada para humano (score {top_score:.2f} < {LOW})")
        context = []
        should_escalate = True

    # ─── PASSO 6: Gera resposta ───────────────────────────────────────────────
    if should_escalate:
        final_response = ESCALATION_MESSAGE

        # Registra para aprendizado futuro
        await register_unknown_question(user_message, phone, db)

        # Marca a conversa como escalada
        await escalate_conversation(conversation.id, db)

        # Salva resposta de escalada
        await save_message(
            conversation_id=conversation.id,
            role="assistant",
            content=final_response,
            db=db,
            intent_score=top_score,
            escalated=True,
        )

    else:
        # Chama o Claude com contexto do FAQ e histórico
        try:
            result = await generate_response(
                user_message=user_message,
                faq_context=context,
                conversation_history=history,
            )
            final_response = result["response"]

            await save_message(
                conversation_id=conversation.id,
                role="assistant",
                content=final_response,
                db=db,
                intent_score=top_score,
                faq_matched=faq_matched_id,
                escalated=False,
            )

        except Exception as e:
            logger.error(f"[{phone}] Erro ao chamar Claude: {e}")
            final_response = (
                "Desculpe, ocorreu um erro interno. "
                "Por favor, tente novamente em instantes ou entre em contato com o CSC diretamente."
            )
            await save_message(
                conversation_id=conversation.id,
                role="assistant",
                content=final_response,
                db=db,
            )

    return final_response
