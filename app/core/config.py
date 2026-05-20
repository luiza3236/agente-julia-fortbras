"""
config.py — Configurações centralizadas da aplicação.

Todas as variáveis de ambiente são lidas aqui.
Outros módulos importam 'settings' daqui (nunca leem .env diretamente).
Isso garante que se uma chave mudar, você muda em UM lugar só.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # --- Claude API ---
    anthropic_api_key: str

    # --- Evolution API (WhatsApp) ---
    evolution_api_url: str = "http://localhost:8080"
    evolution_api_key: str = "chave-temporaria"   # Opcional durante testes locais
    evolution_instance_name: str = "agente-csc"

    # --- Thresholds de confiança do agente ---
    # Score >= HIGH: responde direto com FAQ (alta confiança)
    # Score entre LOW e HIGH: Claude usa FAQ como contexto
    # Score < LOW: escala para humano
    similarity_threshold_high: float = 0.82
    similarity_threshold_low: float = 0.55

    # Quantas mensagens anteriores manter no contexto da conversa
    max_conversation_history: int = 10

    # Número WhatsApp para receber notificação de escalada (5511999999999)
    human_escalation_phone: str = ""

    environment: str = "development"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Instância única importada por todos os módulos
settings = Settings()
