"""
Modelos Pydantic para estructurar datos de GitHub Trending
"""
from pydantic import BaseModel, Field
from datetime import datetime


class Repository(BaseModel):
    """Representa un repositorio de GitHub Trending."""
    name: str = Field(..., description="Nombre del repo (autor/nombre)")
    author: str = Field(..., description="Autor del repositorio")
    repo_name: str = Field(..., description="Nombre corto del repo")
    description: str | None = Field(None, description="Descripción del repo")
    language: str | None = Field(None, description="Lenguaje principal")
    stars_total: int = Field(0, description="Total de estrellas")
    stars_today: int = Field(0, description="Estrellas ganadas hoy")
    forks: int = Field(0, description="Número de forks")
    url: str = Field(..., description="URL del repositorio")
    topics: list[str] = Field(default_factory=list, description="Topics/tags")
    scraped_at: datetime = Field(default_factory=datetime.now)

    @property
    def full_text(self) -> str:
        """Texto completo para embeddings."""
        parts = [
            f"Repositorio: {self.name}",
            f"Descripción: {self.description or 'Sin descripción'}",
            f"Lenguaje: {self.language or 'No especificado'}",
            f"Estrellas: {self.stars_total}",
        ]
        if self.topics:
            parts.append(f"Topics: {', '.join(self.topics)}")
        return "\n".join(parts)


class ScrapingState(BaseModel):
    """Estado del scraping para checkpoints."""
    last_run: datetime | None = None
    repos_scraped: list[str] = Field(default_factory=list)
    errors: list[dict] = Field(default_factory=list)
