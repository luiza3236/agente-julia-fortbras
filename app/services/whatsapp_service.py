"""
whatsapp_service.py — Envia mensagens via Evolution API.

A Evolution API é o "tradutor" entre seu servidor Python e o WhatsApp.
Você manda um POST para ela, ela entrega a mensagem no WhatsApp.
"""

import asyncio
import logging
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)


# Cache: pushName → número real (ex: "Luiza Lisboa" → "554784490238")
_name_to_phone: dict = {}

def register_contact(push_name: str, phone: str):
    """Registra mapeamento de nome para número real (chamado pelo webhook de contacts)."""
    _name_to_phone[push_name] = phone
    logger.info(f"Contato registrado: {push_name} → {phone}")


async def _resolve_lid_via_api(lid_jid: str, push_name: str) -> str:
    """
    Busca o número real via Evolution API v2 (PostgreSQL).
    Tenta até 3 vezes com intervalo de 2s — contatos novos podem demorar para sincronizar.
    """
    if not push_name:
        return ""

    url = f"{settings.evolution_api_url}/chat/findContacts/{settings.evolution_instance_name}"
    headers = {"apikey": settings.evolution_api_key, "Content-Type": "application/json"}

    for tentativa in range(3):
        if tentativa > 0:
            await asyncio.sleep(2)  # aguarda sincronização para contatos novos

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                r = await client.post(url, headers=headers, json={"where": {}})
                if r.status_code == 200:
                    contacts = r.json()
                    if isinstance(contacts, list):
                        for c in contacts:
                            jid = c.get("remoteJid", "")
                            name = c.get("pushName", "") or ""
                            # Compara ignorando espaços extras; aceita nome parcial
                            if "@s.whatsapp.net" in jid and (
                                name.strip() == push_name.strip()
                                or push_name.strip() in name.strip()
                                or name.strip() in push_name.strip()
                            ):
                                phone = jid.replace("@s.whatsapp.net", "")
                                register_contact(push_name, phone)
                                logger.info(f"LID {lid_jid} resolvido (tentativa {tentativa+1}): '{push_name}' → {phone}")
                                return phone
        except Exception as e:
            logger.warning(f"Tentativa {tentativa+1} falhou para '{push_name}': {e}")

    logger.warning(f"LID {lid_jid} não resolvido após 3 tentativas (pushName: '{push_name}')")
    return ""


async def send_message(phone: str, message: str, push_name: str = "", message_key: dict = None) -> bool:
    """
    Envia mensagem de texto para um número WhatsApp.

    Args:
        phone: Número no formato internacional sem + (ex: 5511999999999)
        message: Texto a ser enviado

    Returns:
        True se enviou com sucesso, False em caso de erro
    """
    # Resolve LID para número real usando pushName
    if "@lid" in phone:
        real_phone = _name_to_phone.get(push_name, "")
        if real_phone:
            logger.info(f"LID {phone} resolvido para {real_phone} via pushName '{push_name}'")
            phone = real_phone
        else:
            # Tenta buscar via Evolution API
            real_phone = await _resolve_lid_via_api(phone, push_name)
            if real_phone:
                phone = real_phone
            else:
                # Última tentativa: enviar direto para o JID LID
                logger.info(f"Tentando enviar direto para LID JID: {phone}")
                # phone já contém o JID completo (ex: 40909781610702@lid), mantém assim

    url = (
        f"{settings.evolution_api_url}/message/sendText"
        f"/{settings.evolution_instance_name}"
    )

    headers = {
        "apikey": settings.evolution_api_key,
        "Content-Type": "application/json",
    }

    payload = {
        "number": phone,
        "text": message,
    }

    # Para contatos LID sem número real resolvido: inclui o quoted message_key
    # Isso permite que o WhatsApp/Baileys roteie a resposta pelo contexto da sessão
    if "@lid" in phone and message_key and message_key.get("id"):
        payload["quoted"] = {
            "key": message_key,
            "message": {"conversation": ""},
        }
        logger.info(f"Enviando com quoted key para LID {phone}: {message_key.get('id')}")

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            logger.info(f"Mensagem enviada com sucesso para {phone}")
            return True

        except httpx.TimeoutException:
            logger.error(f"Timeout ao enviar mensagem para {phone}")
            return False

        except httpx.HTTPStatusError as e:
            logger.error(
                f"Erro HTTP ao enviar para {phone}: "
                f"{e.response.status_code} - {e.response.text}"
            )
            return False

        except Exception as e:
            logger.error(f"Erro inesperado ao enviar para {phone}: {e}")
            return False


async def notify_human_agent(phone_from: str, question: str) -> bool:
    """
    Notifica o atendente humano quando uma conversa é escalada.
    Envia mensagem para o número configurado em HUMAN_ESCALATION_PHONE.
    """
    if not settings.human_escalation_phone:
        logger.warning("HUMAN_ESCALATION_PHONE não configurado. Escalada não notificada.")
        return False

    notification = (
        f"⚠️ *ESCALADA PARA ATENDIMENTO HUMANO*\n\n"
        f"📱 Cliente: {phone_from}\n"
        f"❓ Pergunta não respondida:\n_{question}_\n\n"
        f"Por favor, entre em contato com o cliente."
    )

    return await send_message(settings.human_escalation_phone, notification)
