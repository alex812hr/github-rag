# GitHub RAG: Insight & Trends Agent 🚀

Un sistema de **Generación Aumentada por Recuperación (RAG)** híbrido que combina búsqueda semántica (vectorial) y relacional (grafo) para explorar las tendencias de GitHub.

## 🛠️ Tecnologías

- **IA/LLM:** OpenAI (GPT-4o-mini & Text Embeddings)
- **Orquestación:** LangGraph
- **Base Vectorial:** ChromaDB
- **Base de Grafo:** Amazon Neptune (Gremlin)
- **Scraping:** Playwright
- **Modelado:** Pydantic

## 📋 Requisitos

- Python 3.12+
- OpenAI API Key
- Acceso a AWS Neptune (opcional, el sistema funciona solo con ChromaDB si no está disponible)

## 🚀 Instalación

1.  **Clonar el repositorio:**

    ```bash
    git clone https://github.com/tu-usuario/github-rag.git
    cd github-rag
    ```

2.  **Crear entorno virtual e instalar dependencias:**

    ```bash
    python -m venv .venv
    source .venv/bin/activate  # En Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    playwright install chromium
    ```

3.  **Configurar variables de entorno:**
    Crea un archivo `.env` basado en `.env.example`:
    ```env
    OPENAI_API_KEY=tu_clave_aqui
    ```

## 💻 Uso

### 1. Poblar la base de datos (Pipeline)

Ejecuta el scraper e indexador para obtener los últimos repositorios trending:

```bash
python main.py --scrape
```

### 2. Chat Interactivo (RAG)

Inicia el agente para hacer preguntas sobre los repositorios guardados:

```bash
python main.py --interactive
```

### 3. Exploración de Datos

Si usas Neptune, puedes usar el notebook incluido:

```bash
jupyter notebook explore_neptune.ipynb
```

## 🏗️ Arquitectura

El proyecto sigue una arquitectura modular:

- `scraper/`: Recolección de datos con Playwright.
- `processing/`: Validación y modelos de datos (Pydantic).
- `indexing/`: Almacenamiento en ChromaDB y Neptune.
- `rag/`: Lógica del agente usando LangGraph.

---

Desarrollado para el proyecto Skill-Project.
