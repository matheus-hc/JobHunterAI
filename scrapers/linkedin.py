import asyncio
from typing import List, Dict, Any
from scrapers.base_scraper import BaseScraper
from playwright.async_api import async_playwright

class LinkedinScraper(BaseScraper):
    def __init__(self):
        super().__init__("linkedin")

    async def scrape_jobs(self) -> List[Dict[str, Any]]:
        jobs = []
        async with async_playwright() as p:
            context, page = await self.get_browser_context(p)
            try:
                print("Acessando busca pública de vagas do LinkedIn...")
                # URL de busca pública filtrando por vagas de Python no Brasil publicadas nas últimas 24h (f_TPR=r86400)
                url = "https://www.linkedin.com/jobs/search?keywords=Python&location=Brasil&f_TPR=r86400"
                await page.goto(url, timeout=60000)
                await self.random_delay(4, 7)
                
                # Aguarda carregar os cards de vagas públicos
                job_cards = await page.query_selector_all(".base-card")
                if not job_cards:
                    job_cards = await page.query_selector_all("a[href*='/jobs/view/']")
                    
                print(f"Encontrados {len(job_cards)} possíveis cards de vaga no LinkedIn.")
                
                urls_to_scrape = []
                for card in job_cards[:5]:  # Limitar para testes iniciais
                    href = await card.get_attribute("href")
                    if not href:
                        link_elem = await card.query_selector("a.base-card__full-link") or await card.query_selector("a[href*='/jobs/view/']")
                        if link_elem:
                            href = await link_elem.get_attribute("href")
                            
                    if href:
                        # Limpa query parameters de tracking
                        href = href.split("?")[0]
                        
                        # Extrai dados básicos do card se possível
                        title = "Desenvolvedor Python"
                        company = "Empresa no LinkedIn"
                        location = "Brasil"
                        
                        title_elem = await card.query_selector(".base-search-card__title")
                        if title_elem:
                            title = (await title_elem.inner_text()).strip()
                            
                        company_elem = await card.query_selector(".base-search-card__subtitle")
                        if company_elem:
                            company = (await company_elem.inner_text()).strip()
                            
                        location_elem = await card.query_selector(".job-search-card__location")
                        if location_elem:
                            location = (await location_elem.inner_text()).strip()
                            
                        urls_to_scrape.append({
                            "url": href,
                            "title": title,
                            "company": company,
                            "location": location
                        })
                
                # Remover duplicados
                unique_urls = []
                seen = set()
                for item in urls_to_scrape:
                    if item["url"] not in seen:
                        seen.add(item["url"])
                        unique_urls.append(item)
                
                # Visitar as vagas individualmente
                for idx, job_data in enumerate(unique_urls):
                    parts = job_data["url"].split("/view/")
                    job_id = parts[1].split("/")[0] if len(parts) > 1 else job_data["url"].split("/")[-1]
                    job_data["platform_job_id"] = job_id
                    
                    print(f"Coletando detalhes da vaga {idx+1}/{len(unique_urls)} no LinkedIn: {job_data['url']}")
                    try:
                        await page.goto(job_data["url"], timeout=45000)
                        await self.random_delay(4, 8)
                        
                        # A descrição de vaga pública no LinkedIn costuma residir no seletor '.show-more-less-html__markup'
                        desc_elem = await page.query_selector(".show-more-less-html__markup") or await page.query_selector(".description__text")
                        if desc_elem:
                            description = await desc_elem.inner_text()
                        else:
                            description = await page.locator("body").inner_text()
                            
                        job_data["description"] = description.strip()
                        job_data["salary_range"] = "Não informado"
                        
                        jobs.append(job_data)
                    except Exception as e:
                        print(f"Erro ao obter detalhes da vaga {job_data['url']}: {e}")
                        continue
            except Exception as e:
                print(f"Erro geral no scraper do LinkedIn: {e}")
            finally:
                await context.close()
                
        return jobs
