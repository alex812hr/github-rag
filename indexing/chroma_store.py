"""
Indexación de repositorios en ChromaDB (vectores)
"""
import chromadb
from chromadb.config import Settings
from openai import OpenAI

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from config import (
    OPENAI_API_KEY,
    EMBEDDING_MODEL,
    CHROMA_COLLECTION,
    CHROMA_PERSIST_DIR,
)
from processing.models import Repository


# Cliente OpenAI
openai_client = OpenAI(api_key=OPENAI_API_KEY)

# Cliente ChromaDB (persistente)
chroma_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)


def get_embedding(text: str) -> list[float]:
    """Genera embedding para un texto usando OpenAI."""
    response = openai_client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text
    )
    return response.data[0].embedding


def get_or_create_collection():
    """Obtiene o crea la colección de ChromaDB."""
    return chroma_client.get_or_create_collection(
        name=CHROMA_COLLECTION,
        metadata={"description": "GitHub Trending repositories"}
    )


def index_repository(repo: Repository):
    """Indexa un repositorio en ChromaDB."""
    collection = get_or_create_collection()
    
    # Generar embedding del texto completo
    embedding = get_embedding(repo.full_text)
    
    # Metadata para filtrado
    metadata = {
        "author": repo.author,
        "language": repo.language or "unknown",
        "stars": repo.stars_total,
        "url": repo.url,
        "scraped_at": repo.scraped_at.isoformat(),
    }
    
    # Upsert (actualiza si ya existe)
    collection.upsert(
        ids=[repo.name],
        embeddings=[embedding],
        documents=[repo.full_text],
        metadatas=[metadata]
    )
    
    print(f"  📊 Indexado en ChromaDB: {repo.name}")


def index_repositories(repos: list[Repository]):
    """Indexa múltiples repositorios."""
    print(f"\n🔢 Indexando {len(repos)} repos en ChromaDB...")
    for repo in repos:
        try:
            index_repository(repo)
        except Exception as e:
            print(f"  ❌ Error indexando {repo.name}: {e}")


def search_similar(query: str, n_results: int = 5) -> list[dict]:
    """Busca repositorios similares a una query."""
    collection = get_or_create_collection()
    
    # Generar embedding de la query
    query_embedding = get_embedding(query)
    
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        include=["documents", "metadatas", "distances"]
    )
    
    # Formatear resultados
    formatted = []
    for i, doc in enumerate(results["documents"][0]):
        formatted.append({
            "document": doc,
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i],
        })
    
    return formatted


def get_collection_stats() -> dict:
    """Retorna estadísticas de la colección."""
    collection = get_or_create_collection()
    return {
        "name": collection.name,
        "count": collection.count(),
    }
