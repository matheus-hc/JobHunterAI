import asyncio
from typing import List, Dict, Any
from scrapers.base_scraper import BaseScraper
from playwright.async_api import async_playwright

class ProgramathorScraper(BaseScraper):
    def __init__(self):
        super().__init__("programathor")

    async def scrape_jobs(self) -> List[Dict[str, Any]]:
        jobs = []
        async with async_playwright() as p:
            context, page = await self.get_browser_context(p)
            try:
                print("Acessando Programathor (busca de vagas de Python)...")
                # Acessa a listagem de vagas de Python
                await page.goto("https://programathor.com.br/jobs?utf8=%E2%9C%93&search=Python", timeout=60000)
                
                # Esperar carregar e simular leitura humana. 
                # Se aparecer desafio do Cloudflare, o usuário poderá resolver na tela física que abrirá.
                print("Aguardando carregamento da página. Se houver desafio Cloudflare, resolva-o no navegador.")
                await self.random_delay(4, 7)
                
                # Selecionar os cards de vagas. Geralmente na Programathor são tags 'a' com a classe 'cell-list' ou dentro de contêineres de lista.
                job_cards = await page.query_selector_all(".cell-list")
                if not job_cards:
                    # Fallback caso a classe tenha mudado
                    job_cards = await page.query_selector_all("a[href*='/jobs/']")
                
                print(f"Encontrados {len(job_cards)} possíveis cards de vaga na página.")
                
                urls_to_scrape = []
                # Limitar a 6 vagas para testes iniciais rápidos
                for card in job_cards[:6]:
                    href = await card.get_attribute("href")
                    if not href:
                        # Se o card for uma div, procurar o link interno
                        link_elem = await card.query_selector("a[href*='/jobs/']")
                        if link_elem:
                            href = await link_elem.get_attribute("href")
                    
                    if href:
                        if not href.startswith("http"):
                            href = "https://programathor.com.br" + href
                        
                        # Extrair dados básicos do card
                        title = ""
                        company = ""
                        location = "Remoto"
                        
                        title_elem = await card.query_selector("h3") or await card.query_selector(".cell-list-content-title")
                        if title_elem:
                            title = (await title_elem.inner_text()).strip()
                        
                        # Procurar a empresa (gereralmente um span ou tag de texto ao lado do título)
                        company_elem = await card.query_selector(".cell-list-content-company") or await card.query_selector("span.company-name")
                        if company_elem:
                            company = (await company_elem.inner_text()).strip()
                        else:
                            # Caso não ache seletor específico, tentar ler o texto do card
                            card_text = await card.inner_text()
                            lines = [line.strip() for line in card_text.split("\n") if line.strip()]
                            if len(lines) > 1:
                                company = lines[1]
                        
                        # Limpeza de strings
                        title = title.split("\n")[0].strip() if title else "Desenvolvedor Python"
                        company = company.split("\n")[0].strip() if company else "Não Informada"
                        
                        urls_to_scrape.append({
                            "url": href,
                            "title": title,
                            "company": company,
                            "location": location
                        })
                
                # Remover duplicados pelo link
                unique_urls = []
                seen = set()
                for item in urls_to_scrape:
                    if item["url"] not in seen:
                        seen.add(item["url"])
                        unique_urls.append(item)
                
                # Acessa cada vaga individual para obter a descrição completa
                for idx, job_data in enumerate(unique_urls):
                    # Extrair o ID da vaga a partir da URL
                    # Exemplo: https://programathor.com.br/jobs/12345-desenvolvedor-python
                    parts = job_data["url"].split("/jobs/")
                    if len(parts) > 1:
                        job_id = parts[1].split("-")[0]
                    else:
                        job_id = job_data["url"].split("/")[-1]
                    
                    job_data["platform_job_id"] = job_id
                    
                    print(f"Coletando detalhes da vaga {idx+1}/{len(unique_urls)}: {job_data['url']}")
                    try:
                        await page.goto(job_data["url"], timeout=45000)
                        await self.random_delay(3, 6)
                        
                        # Tentar capturar a descrição usando seletores conhecidos
                        desc_elem = await page.query_selector(".wrapper-content-job") or await page.query_selector(".job-description") or await page.query_selector("div.content")
                        if desc_elem:
                            description = await desc_elem.inner_text()
                        else:
                            # Se não achar o container principal, ler a div de maior relevância ou o body
                            description = await page.locator("body").inner_text()
                        
                        job_data["description"] = description.strip()
                        
                        # Coletar faixas salariais se disponíveis
                        salary_elem = await page.query_selector(".salary") or await page.query_selector("span:has-text('R$')")
                        if salary_elem:
                            job_data["salary_range"] = (await salary_elem.inner_text()).strip()
                        else:
                            job_data["salary_range"] = "Não informado"
                        
                        # Ajustar a localização
                        loc_elem = await page.query_selector(".location") or await page.query_selector("span:has-text('Remoto')") or await page.query_selector("span:has-text('Presencial')")
                        if loc_elem:
                            job_data["location"] = (await loc_elem.inner_text()).strip()
                            
                        jobs.append(job_data)
                    except Exception as e:
                        print(f"Erro ao acessar detalhes da vaga {job_data['url']}: {e}")
                        continue
            except Exception as e:
                print(f"Erro geral no scraper Programathor: {e}")
            finally:
                await context.close()
        
        return jobs
