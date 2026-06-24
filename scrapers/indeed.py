from typing import List, Dict, Any
from scrapers.base_scraper import BaseScraper

class IndeedScraper(BaseScraper):
    def __init__(self):
        super().__init__("indeed")

    async def scrape_jobs(self) -> List[Dict[str, Any]]:
        print("Aviso: O Scraper do Indeed está em modo temporário (placeholder) devido às restrições severas de Cloudflare. Retornando lista vazia...")
        return []
