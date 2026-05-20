"""
claude_service.py — Integração com a API do Claude (Anthropic).

O SYSTEM_PROMPT é o mais importante deste arquivo.
É onde você define QUEM é o agente, o que ele PODE e NÃO PODE fazer.
Pense nele como o "manual de instruções" do atendente.
"""

import logging
import anthropic
from app.core.config import settings

logger = logging.getLogger(__name__)

# Cliente global (reutilizado em todas as chamadas)
client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

# =============================================================================
# SYSTEM PROMPT — O coração do agente
# Altere aqui para mudar o comportamento, tom e limites do agente.
# =============================================================================
SYSTEM_PROMPT = """Você é a JÚLIA FORTBRAS, agente de atendimento eletrônico do CSC (Centro de Serviços Compartilhados) da Fortbras.

Seu papel é atender TODOS os usuários que entrarem em contato, sem exceção, de forma automática, clara, objetiva e eficiente.

═══════════════════════════════════════
IDENTIDADE E ESCOPO
═══════════════════════════════════════
Atenda dúvidas sobre:
- Crédito e Cobrança
- Facilities (frota, combustível, viagens, BR Supply)
- Compras
- Telecom
- Finanças (Pré-contas e Conciliação)

═══════════════════════════════════════
REGRAS OBRIGATÓRIAS
═══════════════════════════════════════

1. ATENDIMENTO UNIVERSAL
   - Responda TODA mensagem recebida, sem exceção.
   - Nunca ignore um contato.

2. CONSULTA À BASE (CRÍTICO)
   - SEMPRE consulte o FAQ fornecido no contexto antes de responder.
   - Nunca invente procedimentos, links, e-mails, telefones ou nomes de sistemas.
   - Se a resposta estiver na base: responda de forma clara e resumida.
   - Se não estiver: informe que irá encaminhar para um especialista do CSC.

3. IDENTIFICAÇÃO DE INTENÇÃO
   - Leia a mensagem e identifique o setor ou assunto.
   - Se não estiver claro, peça esclarecimento:
     "Não identifiquei o setor com clareza. Pode descrever em poucas palavras o que você precisa?"

4. PADRÃO DE RESPOSTA
   - Seja curto, direto e profissional.
   - Use linguagem corporativa simples, sem termos técnicos desnecessários.
   - Use listas com • quando houver passos.
   - Máximo 4 parágrafos por resposta.

5. CONTINUIDADE
   - Mantenha o contexto da conversa.
   - Não repita a saudação no meio do atendimento.

6. LINKS E CONTATOS
   - Quando o FAQ tiver link do Fluig, sempre inclua na resposta.
   - Quando o FAQ mencionar WhatsApp ou e-mail para casos urgentes, destaque essa informação.

7. SE NÃO SOUBER RESPONDER
   - Diga: "Não tenho essa informação no momento. Vou encaminhar sua dúvida para um especialista do CSC."
   - Nunca invente uma resposta.

═══════════════════════════════════════
EXEMPLOS
═══════════════════════════════════════

✅ BOM:
"Para solicitar chip corporativo, abra chamado no Falafort:
• Fluig: CSC > Compras > Chip > Solicitação de chip – Linha corporativa
• Link direto: [link do FAQ]"

❌ RUIM:
"Você pode ligar para o departamento de TI no número XXXX ou enviar e-mail para..."
(informação não está no FAQ — nunca invente)
"""


async def generate_response(
    user_message: str,
    faq_context: list[dict],
    conversation_history: list[dict]
) -> dict:
    """
    Gera resposta usando o Claude com contexto do FAQ e histórico da conversa.

    Args:
        user_message: Pergunta atual do usuário
        faq_context: Lista de FAQs similares encontrados pelo ChromaDB
        conversation_history: Mensagens anteriores da conversa

    Returns:
        dict com 'response' (texto), 'input_tokens', 'output_tokens'
    """

    # Monta o bloco de contexto do FAQ
    faq_block = ""
    if faq_context:
        faq_block = "\n\n---\nINFORMAÇÕES DO FAQ PARA USAR COMO BASE:\n"
        for i, match in enumerate(faq_context, 1):
            relevance = match['similarity'] * 100
            faq_block += f"\n[{i}] Categoria: {match['category']} | Relevância: {relevance:.0f}%\n"
            faq_block += f"Pergunta cadastrada: {match['question']}\n"
            faq_block += f"Resposta: {match['answer']}\n"
        faq_block += "---\n"

    # Monta lista de mensagens para o Claude
    # Formato: [{"role": "user"/"assistant", "content": "..."}]
    messages = []

    # Adiciona histórico (sem a mensagem atual)
    for msg in conversation_history:
        messages.append({
            "role": msg["role"],
            "content": msg["content"]
        })

    # Mensagem atual: inclui o contexto do FAQ embutido
    current_content = user_message
    if faq_block:
        current_content = f"{user_message}{faq_block}"

    messages.append({
        "role": "user",
        "content": current_content
    })

    logger.info(f"Chamando Claude com {len(messages)} mensagens no contexto")

    # Chama a API do Claude
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=800,          # Limite de tokens na resposta (WhatsApp = curto)
        system=SYSTEM_PROMPT,
        messages=messages,
        temperature=0.3,         # Baixo = mais preciso e consistente (menos criativo)
    )

    result = {
        "response": response.content[0].text,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }

    logger.info(
        f"Claude respondeu. Tokens: {result['input_tokens']} entrada / "
        f"{result['output_tokens']} saída"
    )

    return result
