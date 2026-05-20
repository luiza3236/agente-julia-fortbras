"""
test_pipeline.py — Testes do pipeline sem precisar do WhatsApp.

Para rodar: python -m pytest tests/ -v

Esses testes validam a busca semântica do FAQ.
Não chamam a API do Claude para economizar tokens.
"""

import pytest
import sys
import os

# Adiciona o diretório raiz ao path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_faq_file_exists():
    """Verifica se o arquivo FAQ existe e tem conteúdo."""
    import json
    faq_path = "./data/faq.json"
    assert os.path.exists(faq_path), f"FAQ não encontrado em {faq_path}"

    with open(faq_path, "r", encoding="utf-8") as f:
        faq = json.load(f)

    assert len(faq) > 0, "FAQ está vazio"
    assert len(faq) == 38, f"FAQ deveria ter 38 itens, tem {len(faq)}"
    print(f"\nFAQ OK: {len(faq)} itens carregados")


def test_faq_structure():
    """Verifica se todos os itens do FAQ têm os campos obrigatórios."""
    import json
    with open("./data/faq.json", "r", encoding="utf-8") as f:
        faq = json.load(f)

    required_fields = ["id", "category", "question", "answer"]
    for item in faq:
        for field in required_fields:
            assert field in item, f"Campo '{field}' ausente no item: {item.get('id', 'SEM ID')}"
            assert item[field], f"Campo '{field}' vazio no item: {item.get('id')}"


def test_vector_store_search():
    """
    Testa se o ChromaDB retorna resultados para perguntas do FAQ.
    Requer que o loader tenha sido executado antes.
    """
    from app.services.vector_store import VectorStore

    vs = VectorStore()
    total = vs.count()

    if total == 0:
        pytest.skip("ChromaDB vazio. Execute: python -m app.utils.faq_loader")

    # Testa perguntas que devem ter match alto
    test_cases = [
        ("como solicitar chip corporativo", "tel_001"),
        ("cliente inadimplente bloquear crédito", "cred_003"),
        ("carro com multa de trânsito", "fac_008"),
        ("segunda via de boleto", "cred_005"),
    ]

    for query, expected_id in test_cases:
        results = vs.search(query, n_results=3)
        assert results, f"Nenhum resultado para: '{query}'"
        assert results[0]["similarity"] > 0.4, (
            f"Score muito baixo ({results[0]['similarity']:.2f}) para: '{query}'"
        )
        top_ids = [r["id"] for r in results]
        print(f"\n'{query}'\n  → {results[0]['question'][:50]} (score: {results[0]['similarity']:.2f})")


if __name__ == "__main__":
    print("Rodando testes manualmente...\n")
    test_faq_file_exists()
    test_faq_structure()
    test_vector_store_search()
    print("\nTodos os testes passaram!")
