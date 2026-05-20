"""
vector_store.py — Interface com o ChromaDB (banco vetorial).

O que esse arquivo faz:
1. Converte textos em vetores matemáticos (embeddings)
2. Armazena esses vetores no ChromaDB
3. Quando uma pergunta chega, busca os FAQs mais similares

Por que vetores? Porque "chip corporativo" e "linha de celular" são
semanticamente parecidos, mas textualmente diferentes. Vetores capturam
o SIGNIFICADO, não só as palavras.
"""

import os
import logging

logger = logging.getLogger(__name__)


class VectorStore:
    def __init__(self):
        # Importação lazy — só carrega o chromadb quando a primeira mensagem chegar
        # (evita travamento lento na inicialização do servidor)
        import chromadb
        from chromadb.utils import embedding_functions

        # Persiste no disco para não perder ao reiniciar
        os.makedirs("./data/chroma_db", exist_ok=True)

        self.client = chromadb.PersistentClient(path="./data/chroma_db")

        # Embedding padrão do ChromaDB (modelo all-MiniLM-L6-v2 via ONNX).
        # Não exige PyTorch — compatível com qualquer versão do Python.
        # Faz download automático (~90MB) na primeira execução.
        # Funciona bem para português (vocabulário multilingual).
        self.embedding_fn = embedding_functions.DefaultEmbeddingFunction()  # type: ignore

        # Coleção = "tabela" do ChromaDB
        # hnsw:space=cosine: usa similaridade por cosseno (melhor para textos)
        self.collection = self.client.get_or_create_collection(
            name="faq_csc",
            embedding_function=self.embedding_fn,
            metadata={"hnsw:space": "cosine"}
        )

        logger.info(f"VectorStore inicializado. Documentos indexados: {self.collection.count()}")

    def add_documents(self, documents: list[str], metadatas: list[dict], ids: list[str]):
        """
        Indexa documentos no ChromaDB.
        upsert = insere ou atualiza (não duplica se já existir).
        """
        self.collection.upsert(
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
        logger.info(f"{len(documents)} documentos indexados no ChromaDB.")

    def search(self, query: str, n_results: int = 3) -> list[dict]:
        """
        Busca os FAQs mais similares à pergunta do usuário.

        Retorna lista ordenada por similaridade (maior = mais relevante).
        Cada item contém: id, question, answer, category, similarity (0 a 1).
        """
        total = self.collection.count()
        if total == 0:
            logger.warning("ChromaDB vazio! Execute: python -m app.utils.faq_loader")
            return []

        # Não pedir mais resultados do que existem
        n = min(n_results, total)

        results = self.collection.query(
            query_texts=[query],
            n_results=n,
            include=["documents", "metadatas", "distances"]
        )

        if not results["ids"] or not results["ids"][0]:
            return []

        matches = []
        for i, doc_id in enumerate(results["ids"][0]):
            # ChromaDB retorna distância de cosseno: 0=idêntico, 2=oposto
            # Convertemos para similaridade: 1=idêntico, 0=oposto
            distance = results["distances"][0][i]
            similarity = max(0.0, 1.0 - distance)

            matches.append({
                "id": doc_id,
                "question": results["metadatas"][0][i].get("question", ""),
                "answer": results["metadatas"][0][i].get("answer", ""),
                "category": results["metadatas"][0][i].get("category", ""),
                "similarity": round(similarity, 3)
            })

        return matches

    def count(self) -> int:
        """Retorna quantos documentos estão indexados."""
        return self.collection.count()
