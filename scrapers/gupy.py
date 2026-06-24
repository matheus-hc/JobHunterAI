import asyncio
from typing import List, Dict, Any
from scrapers.base_scraper import BaseScraper
from playwright.async_api import async_playwright

class GupyScraper(BaseScraper):
    def __init__(self):
        super().__init__("gupy")

    async def scrape_jobs(self) -> List[Dict[str, Any]]:
        jobs = []
        async with async_playwright() as p:
            context, page = await self.get_browser_context(p)
            try:
                print("Acessando o Portal de Vagas da Gupy...")
                await page.goto("https://portal.gupy.io/", timeout=60000)
                await self.random_delay(3, 6)
                
                # Tentar encontrar o campo de pesquisa do portal
                search_input = None
                selectors = [
                    "input[placeholder*='Cargo' i]",
                    "input[placeholder*='busca' i]",
                    "input[placeholder*='vaga' i]",
                    "input[type='text']",
                    "input"
                ]
                
                selected_selector = ""
                for selector in selectors:
                    try:
                        elem = await page.query_selector(selector)
                        if elem and await elem.is_visible():
                            search_input = elem
                            selected_selector = selector
                            print(f"Campo de busca da Gupy encontrado usando: {selector}")
                            break
                    except:
                        continue
                
                if search_input:
                    await search_input.click()
                    await self.random_delay(0.5, 1.2)
                    await self.human_type(page, selected_selector, "Python")
                    await self.random_delay(0.5, 1.0)
                    await page.keyboard.press("Enter")
                    print("Busca submetida na Gupy. Aguardando listagem...")
                    await self.random_delay(5, 8)
                else:
                    print("Não foi possível encontrar a barra de busca da Gupy. Tentando prosseguir...")
                
                # Vagas da Gupy são links para subdomínios de empresas (*.gupy.io/jobs/1234)
                # ou links internos (/jobs/1234)
                job_links = await page.query_selector_all("a[href*='/jobs/']")
                print(f"Encontrados {len(job_links)} links contendo /jobs/ na página da Gupy.")
                
                urls_to_scrape = []
                for link in job_links[:6]: # Limitar a 6 para testes
                    href = await link.get_attribute("href")
                    if href:
                        # Se for link relativo, concatena o portal da Gupy
                        if href.startswith("/"):
                            href = "https://portal.gupy.io" + href
                            
                        # Tentar capturar o título e empresa do card antes de navegar
                        title = "Desenvolvedor Python"
                        company = "Empresa Parceira Gupy"
                        
                        # Tentar seletores comuns do card
                        title_elem = await link.query_selector("h3") or await link.query_selector("h2") or await link.query_selector("[class*='title']")
                        if title_elem:
                            title = (await title_elem.inner_text()).strip()
                            
                        company_elem = await link.query_selector("[class*='company']") or await link.query_selector("p")
                        if company_elem:
                            company = (await company_elem.inner_text()).strip()
                            
                        urls_to_scrape.append({
                            "url": href,
                            "title": title,
                            "company": company,
                            "location": "Remoto/Híbrido"
                        })
                
                # Remover duplicados
                unique_urls = []
                seen = set()
                for item in urls_to_scrape:
                    if item["url"] not in seen:
                        seen.add(item["url"])
                        unique_urls.append(item)
                
                # Navegar em cada vaga para extrair detalhes completos
                for idx, job_data in enumerate(unique_urls):
                    # Extrair o ID da vaga e subdomínio da empresa
                    # Exemplo: https://company.gupy.io/jobs/12345
                    parts = job_data["url"].split("/jobs/")
                    job_id = parts[1].split("?")[0] if len(parts) > 1 else job_data["url"].split("/")[-1]
                    job_data["platform_job_id"] = job_id
                    
                    print(f"Coletando detalhes da vaga {idx+1}/{len(unique_urls)} na Gupy: {job_data['url']}")
                    try:
                        await page.goto(job_data["url"], timeout=45000)
                        await self.random_delay(3, 5)
                        
                        # Descrição na Gupy costuma ficar em seções com [data-testid="text-description"] ou tag <article>
                        desc_elem = await page.query_selector("[data-testid='text-description']") or await page.query_selector("article") or await page.query_selector("main")
                        if desc_elem:
                            description = await desc_elem.inner_text()
                        else:
                            description = await page.locator("body").inner_text()
                            
                        job_data["description"] = description.strip()
                        
                        # Tentar obter local e salário se existirem na página interna
                        # Gupy costuma ter badges de local e tipo de vaga no topo
                        location_elem = await page.query_selector("[data-testid='job-location']") or await page.query_selector("[class*='location']")
                        if location_elem:
                            job_data["location"] = (await location_elem.inner_text()).strip()
                            
                        company_name_elem = await page.query_selector("[class*='company-name']") or await page.query_selector("h2")
                        if company_name_elem:
                            job_data["company"] = (await company_name_elem.inner_text()).strip()
                            
                        job_data["salary_range"] = "Não informado (Gupy)"
                        
                        jobs.append(job_data)
                    except Exception as e:
                        print(f"Erro ao acessar vaga individual {job_data['url']}: {e}")
                        continue
            except Exception as e:
                print(f"Erro geral no scraper da Gupy: {e}")
            finally:
                await context.close()
                
        return jobs
