"""
faq_loader.py — Carrega o FAQ do arquivo JSON para o ChromaDB.

Execute este script sempre que:
- Iniciar o projeto pela primeira vez
- Adicionar novas perguntas ao faq.json
- Editar respostas existentes

Comando: python -m app.utils.faq_loader
"""

import json
import os
import sys
import logging

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)


def build_document_text(item: dict) -> str:
    """
    Monta o texto que será convertido em embedding (vetor).

    Estratégia: incluir pergunta + palavras-chave + variações
    Quanto mais contexto semântico, melhor a busca.
    """
    parts = [f"Pergunta: {item['question']}"]

    if item.get("keywords"):
        parts.append(f"Termos relacionados: {', '.join(item['keywords'])}")

    if item.get("variations"):
        parts.append(f"Também pode ser: {'; '.join(item['variations'])}")

    parts.append(f"Categoria: {item['category']}")

    return "\n".join(parts)


def load_faq_to_chromadb(faq_path: str = "./data/faq.json"):
    """
    Lê o faq.json e indexa todos os itens no ChromaDB.
    """
    if not os.path.exists(faq_path):
        logger.error(f"Arquivo não encontrado: {faq_path}")
        logger.error("Certifique-se de estar rodando do diretório raiz do projeto.")
        sys.exit(1)

    with open(faq_path, "r", encoding="utf-8") as f:
        faq_data = json.load(f)

    logger.info(f"FAQ carregado: {len(faq_data)} itens encontrados.")

    # Importa aqui para evitar erro de importação circular
    from app.services.vector_store import VectorStore
    vector_store = VectorStore()

    documents = []
    metadatas = []
    ids = []

    for item in faq_data:
        # Validação básica
        if not item.get("id") or not item.get("question") or not item.get("answer"):
            logger.warning(f"Item inválido ignorado: {item}")
            continue

        doc_text = build_document_text(item)

        documents.append(doc_text)
        metadatas.append({
            "id": item["id"],
            "category": item.get("category", ""),
            "question": item["question"],
            "answer": item["answer"],
        })
        ids.append(item["id"])

    if not documents:
        logger.error("Nenhum documento válido encontrado no FAQ.")
        sys.exit(1)

    logger.info("Indexando no ChromaDB... (pode demorar na primeira vez)")
    vector_store.add_documents(documents, metadatas, ids)

    total = vector_store.count()
    logger.info(f"Concluido! Total de itens no ChromaDB: {total}")

    # Teste rápido de busca
    logger.info("\nTeste de busca semantica:")
    test_queries = [
        "como pedir chip",
        "cliente com credito bloqueado",
        "carro com multa",
    ]
    for q in test_queries:
        results = vector_store.search(q, n_results=1)
        if results:
            top = results[0]
            logger.info(f"  '{q}' → '{top['question'][:50]}' (score: {top['similarity']:.2f})")


if __name__ == "__main__":
    load_faq_to_chromadb()
