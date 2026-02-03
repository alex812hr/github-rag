"""
GitHub RAG - Punto de entrada principal
"""
import sys
from pathlib import Path

# Agregar directorio raíz al path
sys.path.insert(0, str(Path(__file__).parent))

from scraper.github_scraper import scrape_trending
from indexing.chroma_store import index_repositories as index_vectors, get_collection_stats
from indexing.neptune_store import index_repositories as index_graph, get_graph_stats
from rag.agent import ask


def run_pipeline():
    """Ejecuta el pipeline completo: scrape → index → ready for RAG."""
    print("=" * 60)
    print("🚀 GitHub RAG Pipeline")
    print("=" * 60)
    
    # 1. Scraping
    print("\n📥 FASE 1: Scraping GitHub Trending")
    repos = scrape_trending()
    print(f"   Obtenidos: {len(repos)} repositorios")
    
    # 2. Indexación vectorial
    print("\n📊 FASE 2: Indexación en ChromaDB")
    index_vectors(repos)
    stats = get_collection_stats()
    print(f"   Total en ChromaDB: {stats['count']} documentos")
    
    # 3. Indexación en grafo
    print("\n🔗 FASE 3: Indexación en Neptune")
    try:
        index_graph(repos)
        graph_stats = get_graph_stats()
        print(f"   Repos: {graph_stats['repos']}, Devs: {graph_stats['developers']}, Langs: {graph_stats['languages']}")
    except Exception as e:
        print(f"   ⚠️  Neptune no disponible (requiere túnel SSH): {type(e).__name__}")
        print("   ℹ️  El sistema funcionará solo con ChromaDB (búsqueda vectorial)")
    
    print("\n" + "=" * 60)
    print("✅ Pipeline completado. Listo para consultas RAG.")
    print("=" * 60)


def interactive_mode():
    """Modo interactivo para hacer preguntas."""
    print("\n🤖 Modo interactivo (escribe 'salir' para terminar)\n")
    
    while True:
        question = input("Tu pregunta: ").strip()
        if question.lower() in ['salir', 'exit', 'quit']:
            break
        if not question:
            continue
        
        print("\nPensando...")
        response = ask(question)
        print(f"\n📝 {response}\n")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="GitHub RAG Pipeline")
    parser.add_argument("--scrape", action="store_true", help="Ejecutar scraping e indexación")
    parser.add_argument("--ask", type=str, help="Hacer una pregunta directamente")
    parser.add_argument("--interactive", action="store_true", help="Modo interactivo")
    
    args = parser.parse_args()
    
    if args.scrape:
        run_pipeline()
    elif args.ask:
        response = ask(args.ask)
        print(f"\n{response}")
    elif args.interactive:
        interactive_mode()
    else:
        print("Uso:")
        print("  python main.py --scrape       # Ejecutar pipeline")
        print("  python main.py --ask 'pregunta' # Hacer una pregunta")
        print("  python main.py --interactive  # Modo interactivo")
