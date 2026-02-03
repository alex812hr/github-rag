"""
Agente RAG híbrido con LangGraph
Combina búsqueda vectorial (ChromaDB) + grafo (Neptune) si está disponible
"""
from typing import TypedDict
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from config import OPENAI_API_KEY, LLM_MODEL
from indexing.chroma_store import search_similar

# Flag para saber si Neptune está disponible
NEPTUNE_AVAILABLE = False
try:
    from indexing.neptune_store import get_repos_by_language, get_repos_by_developer, query as gremlin_query
    # Intentar una conexión simple
    gremlin_query("g.V().limit(1)")
    NEPTUNE_AVAILABLE = True
    print("✅ Neptune conectado")
except Exception:
    print("ℹ️  Neptune no disponible - usando solo ChromaDB")


# Estado del agente
class AgentState(TypedDict):
    question: str
    vector_context: list[dict]
    graph_context: list[dict]
    combined_context: str
    response: str


# LLM
llm = ChatOpenAI(model=LLM_MODEL, api_key=OPENAI_API_KEY, temperature=0)


def search_vectors(state: AgentState) -> dict:
    """Busca en ChromaDB (vectores)."""
    print("📊 Buscando en vectores...")
    results = search_similar(state['question'], n_results=5)
    return {"vector_context": results}


def search_graph(state: AgentState) -> dict:
    """Busca en Neptune (grafos) - si está disponible."""
    print("🔗 Buscando en grafo...")
    
    if not NEPTUNE_AVAILABLE:
        print("   (Neptune no disponible)")
        return {"graph_context": []}
    
    question = state['question'].lower()
    graph_results = []
    
    # Detectar patrones en la pregunta
    languages = ['python', 'javascript', 'typescript', 'rust', 'go', 'java']
    for lang in languages:
        if lang in question:
            try:
                repos = get_repos_by_language(lang.capitalize())
                graph_results.extend(repos)
            except:
                pass
            break
    
    return {"graph_context": graph_results[:5]}


def merge_context(state: AgentState) -> dict:
    """Fusiona contexto de vectores y grafo."""
    print("🔀 Fusionando contextos...")
    
    parts = []
    
    # Contexto vectorial
    if state.get('vector_context'):
        parts.append("## Repositorios encontrados:")
        for i, r in enumerate(state['vector_context'][:5], 1):
            doc = r.get('document', str(r))
            parts.append(f"{i}. {doc[:400]}")
    
    # Contexto de grafo
    if state.get('graph_context'):
        parts.append("\n## Relaciones del grafo:")
        for r in state['graph_context'][:3]:
            name = r.get('name', 'N/A')
            parts.append(f"- {name}")
    
    combined = "\n".join(parts) if parts else "No se encontró información relevante."
    return {"combined_context": combined}


def generate_response(state: AgentState) -> dict:
    """Genera respuesta con LLM."""
    print("💬 Generando respuesta...")
    
    prompt = f"""Eres un asistente experto en repositorios de GitHub Trending.
Usa el siguiente contexto para responder la pregunta del usuario.
Si no tienes información suficiente, dilo claramente.

CONTEXTO:
{state.get('combined_context', 'Sin contexto')}

PREGUNTA: {state['question']}

RESPUESTA:"""
    
    response = llm.invoke([HumanMessage(content=prompt)])
    return {"response": response.content}


def create_agent():
    """Crea el grafo del agente LangGraph."""
    workflow = StateGraph(AgentState)
    
    # Agregar nodos
    workflow.add_node("search_vectors", search_vectors)
    workflow.add_node("search_graph", search_graph)
    workflow.add_node("merge_context", merge_context)
    workflow.add_node("generate_response", generate_response)
    
    # Flujo secuencial (más simple y compatible)
    workflow.set_entry_point("search_vectors")
    workflow.add_edge("search_vectors", "search_graph")
    workflow.add_edge("search_graph", "merge_context")
    workflow.add_edge("merge_context", "generate_response")
    workflow.add_edge("generate_response", END)
    
    return workflow.compile()


def ask(question: str) -> str:
    """Interfaz simple para hacer preguntas al agente."""
    print(f"\n🔍 Pregunta: {question}")
    
    agent = create_agent()
    
    initial_state = {
        "question": question,
        "vector_context": [],
        "graph_context": [],
        "combined_context": "",
        "response": "",
    }
    
    result = agent.invoke(initial_state)
    return result['response']


if __name__ == "__main__":
    # Ejemplo de uso
    question = "¿Qué repositorios de Python están trending?"
    response = ask(question)
    print(f"\n📝 Respuesta:\n{response}")
