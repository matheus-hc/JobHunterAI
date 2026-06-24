import asyncio
from typing import List, Dict, Any
from scrapers.base_scraper import BaseScraper
from playwright.async_api import async_playwright

class RemotarScraper(BaseScraper):
    def __init__(self):
        super().__init__("remotar")

    async def scrape_jobs(self) -> List[Dict[str, Any]]:
        jobs = []
        async with async_playwright() as p:
            context, page = await self.get_browser_context(p)
            try:
                print("Acessando a página inicial da Remotar...")
                await page.goto("https://remotar.com.br/", timeout=60000)
                await self.random_delay(3, 5)
                
                # Tentar localizar o input de busca da página inicial de forma flexível
                search_input = None
                selectors = [
                    "input[placeholder*='vaga' i]",
                    "input[placeholder*='buscar' i]",
                    "input[placeholder*='Cargo' i]",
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
                            print(f"Campo de busca encontrado usando: {selector}")
                            break
                    except:
                        continue
                
                if search_input:
                    # Clica e digita com comportamento humano
                    await search_input.click()
                    await self.random_delay(0.5, 1.2)
                    await self.human_type(page, selected_selector, "Python")
                    await self.random_delay(0.5, 1.0)
                    await page.keyboard.press("Enter")
                    print("Busca submetida. Aguardando carregamento dos resultados...")
                    await self.random_delay(4, 7)
                else:
                    # Se falhar em achar a busca, tenta ir direto para a listagem geral
                    print("Não foi possível detectar o campo de busca. Navegando diretamente para a listagem geral...")
                    await page.goto("https://remotar.com.br/vagas", timeout=60000)
                    await self.random_delay(4, 6)

                # Vagas na Remotar contêm '/job/' na URL do link
                job_links = await page.query_selector_all("a[href*='/job/']")
                print(f"Encontrados {len(job_links)} possíveis links de vagas.")
                
                urls_to_scrape = []
                # Limitar a 6 vagas para testes iniciais
                for link in job_links[:6]:
                    href = await link.get_attribute("href")
                    if href:
                        if not href.startswith("http"):
                            href = "https://remotar.com.br" + href
                        
                        # Tentar coletar metadados básicos no próprio card
                        title = "Desenvolvedor Python (Remoto)"
                        company = "Não Informada"
                        
                        title_elem = await link.query_selector("h2") or await link.query_selector("h3") or await link.query_selector(".job-title")
                        if title_elem:
                            title = (await title_elem.inner_text()).strip()
                            
                        company_elem = await link.query_selector(".company-name") or await link.query_selector(".company")
                        if company_elem:
                            company = (await company_elem.inner_text()).strip()
                            
                        urls_to_scrape.append({
                            "url": href,
                            "title": title,
                            "company": company,
                            "location": "Remoto"
                        })
                
                # Remover duplicatas de links coletados
                unique_urls = []
                seen = set()
                for item in urls_to_scrape:
                    if item["url"] not in seen:
                        seen.add(item["url"])
                        unique_urls.append(item)
                
                # Coletar detalhes internos de cada vaga
                for idx, job_data in enumerate(unique_urls):
                    parts = job_data["url"].split("/job/")
                    if len(parts) > 1:
                        # Extrai o ID numérico ou slug que identifica a vaga
                        job_id = parts[1].split("/")[0]
                    else:
                        job_id = job_data["url"].split("/")[-1]
                        
                    job_data["platform_job_id"] = job_id
                    
                    print(f"Coletando detalhes da vaga {idx+1}/{len(unique_urls)}: {job_data['url']}")
                    try:
                        await page.goto(job_data["url"], timeout=45000)
                        await self.random_delay(3, 5)
                        
                        # Extrair descrição da vaga
                        desc_elem = await page.query_selector(".job-description") or await page.query_selector(".description") or await page.query_selector("article") or await page.query_selector("div.content")
                        if desc_elem:
                            description = await desc_elem.inner_text()
                        else:
                            description = await page.locator("body").inner_text()
                            
                        job_data["description"] = description.strip()
                        
                        # Coletar faixa salarial se disponível
                        salary_elem = await page.query_selector(".salary") or await page.query_selector("span:has-text('R$')")
                        if salary_elem:
                            job_data["salary_range"] = (await salary_elem.inner_text()).strip()
                        else:
                            job_data["salary_range"] = "Não informado"
                        
                        # Validar se o título/empresa na página interna é mais completo
                        company_page_elem = await page.query_selector(".company-header h1") or await page.query_selector(".company-title")
                        if company_page_elem:
                            company_text = (await company_page_elem.inner_text()).strip()
                            job_data["company"] = company_text.replace("Vagas na", "").strip()
                            
                        jobs.append(job_data)
                    except Exception as e:
                        print(f"Erro ao acessar detalhes da vaga {job_data['url']}: {e}")
                        continue
            except Exception as e:
                print(f"Erro geral no scraper Remotar: {e}")
            finally:
                await context.close()
                
        return jobs
