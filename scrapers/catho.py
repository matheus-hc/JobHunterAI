from typing import List, Dict, Any
from scrapers.base_scraper import BaseScraper

class CathoScraper(BaseScraper):
    def __init__(self):
        super().__init__("catho")

    async def scrape_jobs(self) -> List[Dict[str, Any]]:
        print("Aviso: O Scraper da Catho está em modo temporário (placeholder) devido às restrições severas de Cloudflare. Retornando lista vazia...")
        return []
