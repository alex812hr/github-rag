"""
Scraper de GitHub Trending usando Playwright
"""
import json
import re
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright, Page
from tenacity import retry, stop_after_attempt, wait_exponential

import sys
sys.path.append(str(Path(__file__).parent.parent))

from config import GITHUB_TRENDING_URL, REQUEST_TIMEOUT, MAX_RETRIES, CHECKPOINTS_FILE
from processing.models import Repository, ScrapingState


def load_checkpoint() -> ScrapingState:
    """Carga el estado del checkpoint."""
    if CHECKPOINTS_FILE.exists():
        data = json.loads(CHECKPOINTS_FILE.read_text())
        return ScrapingState(**data)
    return ScrapingState()


def save_checkpoint(state: ScrapingState):
    """Guarda el estado actual."""
    CHECKPOINTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    CHECKPOINTS_FILE.write_text(state.model_dump_json(indent=2))


def parse_stars(text: str) -> int:
    """Convierte '1,234' o '1.2k' a entero."""
    if not text:
        return 0
    text = text.strip().replace(",", "")
    if "k" in text.lower():
        return int(float(text.lower().replace("k", "")) * 1000)
    try:
        return int(text)
    except ValueError:
        return 0


@retry(stop=stop_after_attempt(MAX_RETRIES), wait=wait_exponential(min=1, max=10))
def scrape_trending(language: str | None = None) -> list[Repository]:
    """
    Scrapea GitHub Trending y retorna lista de repositorios.
    
    Args:
        language: Filtrar por lenguaje (ej: 'python', 'javascript')
    """
    url = GITHUB_TRENDING_URL
    if language:
        url = f"{url}/{language}"
    
    repos = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        print(f"🌐 Navegando a {url}...")
        page.goto(url, wait_until="networkidle", timeout=REQUEST_TIMEOUT)
        
        # Esperar a que carguen los repos
        page.wait_for_selector("article.Box-row", timeout=10000)
        
        articles = page.query_selector_all("article.Box-row")
        print(f"📦 Encontrados {len(articles)} repositorios")
        
        for article in articles:
            try:
                # Nombre completo (autor/repo)
                name_el = article.query_selector("h2 a")
                if not name_el:
                    continue
                
                full_name = name_el.inner_text().strip().replace("\n", "").replace(" ", "")
                full_name = re.sub(r'\s+', '', full_name)
                
                parts = full_name.split("/")
                author = parts[0] if len(parts) > 0 else ""
                repo_name = parts[1] if len(parts) > 1 else full_name
                
                # Descripción
                desc_el = article.query_selector("p")
                description = desc_el.inner_text().strip() if desc_el else None
                
                # Lenguaje
                lang_el = article.query_selector("[itemprop='programmingLanguage']")
                language_name = lang_el.inner_text().strip() if lang_el else None
                
                # Estrellas totales
                stars_el = article.query_selector("a[href$='/stargazers']")
                stars_total = parse_stars(stars_el.inner_text() if stars_el else "0")
                
                # Estrellas hoy
                stars_today_el = article.query_selector("span.d-inline-block.float-sm-right")
                stars_today_text = stars_today_el.inner_text() if stars_today_el else "0"
                stars_today = parse_stars(stars_today_text.split()[0] if stars_today_text else "0")
                
                # Forks
                forks_el = article.query_selector("a[href$='/forks']")
                forks = parse_stars(forks_el.inner_text() if forks_el else "0")
                
                # URL
                href = name_el.get_attribute("href")
                url = f"https://github.com{href}" if href else ""
                
                repo = Repository(
                    name=full_name,
                    author=author,
                    repo_name=repo_name,
                    description=description,
                    language=language_name,
                    stars_total=stars_total,
                    stars_today=stars_today,
                    forks=forks,
                    url=url,
                    topics=[],  # Se pueden obtener visitando cada repo
                )
                repos.append(repo)
                print(f"  ✅ {repo.name} ({repo.language})")
                
            except Exception as e:
                print(f"  ❌ Error parseando repo: {e}")
        
        browser.close()
    
    return repos


def main():
    """Ejecuta el scraping y guarda checkpoint."""
    print("🚀 Iniciando scraping de GitHub Trending...")
    
    state = load_checkpoint()
    
    try:
        repos = scrape_trending()
        
        # Actualizar estado
        state.last_run = datetime.now()
        state.repos_scraped = [r.name for r in repos]
        save_checkpoint(state)
        
        print(f"\n✅ Scrapeados {len(repos)} repositorios")
        print(f"📁 Checkpoint guardado en {CHECKPOINTS_FILE}")
        
        return repos
        
    except Exception as e:
        state.errors.append({"time": datetime.now().isoformat(), "error": str(e)})
        save_checkpoint(state)
        raise


if __name__ == "__main__":
    repos = main()
    for repo in repos[:5]:
        print(f"\n{repo.model_dump_json(indent=2)}")
