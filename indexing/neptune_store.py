"""
Indexación de repositorios en Amazon Neptune (grafos)
"""
import ssl
from gremlin_python.driver import client, serializer

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from config import GREMLIN_URL
from processing.models import Repository


def create_gremlin_client():
    """Crea cliente Gremlin con SSL para Neptune."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    
    return client.Client(
        GREMLIN_URL, 'g',
        message_serializer=serializer.GraphSONSerializersV3d0(),
        ssl_context=ctx
    )


def query(gremlin_query: str):
    """Ejecuta una query Gremlin."""
    c = create_gremlin_client()
    result = c.submit(gremlin_query).all().result()
    c.close()
    return result


def index_repository(repo: Repository):
    """
    Indexa un repositorio en Neptune creando nodos y relaciones.
    
    Modelo:
    - (Repository)
    - (Developer) -[creó]-> (Repository)
    - (Repository) -[usa]-> (Language)
    """
    c = create_gremlin_client()
    
    try:
        # 1. Crear o actualizar nodo Repository
        c.submit(f"""
            g.V().has('Repo', 'name', '{repo.name}')
            .fold()
            .coalesce(
                unfold(),
                addV('Repo')
                    .property('name', '{repo.name}')
            )
            .property('description', '{(repo.description or "").replace("'", "")}')
            .property('url', '{repo.url}')
            .property('stars', {repo.stars_total})
            .property('forks', {repo.forks})
        """).all().result()
        
        # 2. Crear nodo Developer y relación 'creó'
        c.submit(f"""
            g.V().has('Developer', 'username', '{repo.author}')
            .fold()
            .coalesce(unfold(), addV('Developer').property('username', '{repo.author}'))
        """).all().result()
        
        c.submit(f"""
            g.V().has('Developer', 'username', '{repo.author}').as('d')
            .V().has('Repo', 'name', '{repo.name}').as('r')
            .coalesce(
                select('d').outE('creo').where(inV().as('r')),
                addE('creo').from('d').to('r')
            )
        """).all().result()
        
        # 3. Crear nodo Language y relación 'usa' (si existe)
        if repo.language:
            c.submit(f"""
                g.V().has('Language', 'name', '{repo.language}')
                .fold()
                .coalesce(unfold(), addV('Language').property('name', '{repo.language}'))
            """).all().result()
            
            c.submit(f"""
                g.V().has('Repo', 'name', '{repo.name}').as('r')
                .V().has('Language', 'name', '{repo.language}').as('l')
                .coalesce(
                    select('r').outE('usa').where(inV().as('l')),
                    addE('usa').from('r').to('l')
                )
            """).all().result()
        
        print(f"  🔗 Indexado en Neptune: {repo.name}")
        
    finally:
        c.close()


def index_repositories(repos: list[Repository]):
    """Indexa múltiples repositorios en Neptune."""
    print(f"\n🔗 Indexando {len(repos)} repos en Neptune...")
    for repo in repos:
        try:
            index_repository(repo)
        except Exception as e:
            print(f"  ❌ Error indexando {repo.name}: {e}")


def get_repos_by_language(language: str) -> list[dict]:
    """Obtiene repos que usan un lenguaje específico."""
    result = query(f"""
        g.V().has('Language', 'name', '{language}')
        .in('usa')
        .elementMap()
    """)
    return result


def get_repos_by_developer(username: str) -> list[dict]:
    """Obtiene repos creados por un desarrollador."""
    result = query(f"""
        g.V().has('Developer', 'username', '{username}')
        .out('creo')
        .elementMap()
    """)
    return result


def get_graph_stats() -> dict:
    """Estadísticas del grafo."""
    return {
        "repos": query("g.V().hasLabel('Repo').count()")[0],
        "developers": query("g.V().hasLabel('Developer').count()")[0],
        "languages": query("g.V().hasLabel('Language').count()")[0],
        "relations": query("g.E().count()")[0],
    }
