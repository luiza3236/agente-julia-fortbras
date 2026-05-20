"""
conversation.py — Modelos de banco de dados (tabelas).

Cada classe = uma tabela no SQLite.
O SQLAlchemy cria as tabelas automaticamente ao iniciar o servidor.
"""

import uuid
from sqlalchemy import Column, String, DateTime, Boolean, Float, ForeignKey, Text, Integer
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


def generate_uuid():
    return str(uuid.uuid4())


class Conversation(Base):
    """
    Representa uma sessão de conversa com um cliente.
    Um cliente pode ter várias conversas ao longo do tempo.
    """
    __tablename__ = "conversations"

    id = Column(String, primary_key=True, default=generate_uuid)
    phone = Column(String, nullable=False, index=True)  # ex: 5511999999999
    started_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # active = atendimento em andamento
    # escalated = transferido para humano
    # closed = encerrado
    status = Column(String, default="active")

    # Uma conversa tem muitas mensagens
    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.timestamp"
    )


class Message(Base):
    """
    Representa uma mensagem individual dentro de uma conversa.
    Guarda tanto as mensagens do cliente quanto as respostas do agente.
    """
    __tablename__ = "messages"

    id = Column(String, primary_key=True, default=generate_uuid)
    conversation_id = Column(String, ForeignKey("conversations.id"), nullable=False, index=True)
    role = Column(String, nullable=False)        # "user" ou "assistant"
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=func.now())

    # Metadados de IA — para análise e melhoria futura
    intent_score = Column(Float, nullable=True)  # Similaridade do ChromaDB (0.0 a 1.0)
    faq_matched = Column(String, nullable=True)  # ID do FAQ utilizado (ex: "cred_001")
    escalated = Column(Boolean, default=False)   # True se foi escalado para humano

    conversation = relationship("Conversation", back_populates="messages")


class UnknownQuestion(Base):
    """
    Registra perguntas que o agente não soube responder.
    Você revisa essa tabela periodicamente para enriquecer o FAQ.
    """
    __tablename__ = "unknown_questions"

    id = Column(String, primary_key=True, default=generate_uuid)
    question = Column(Text, nullable=False)
    phone = Column(String, nullable=True)
    created_at = Column(DateTime, default=func.now())
    reviewed = Column(Boolean, default=False)  # True após adicionar ao FAQ
    notes = Column(Text, nullable=True)        # Suas anotações ao revisar
