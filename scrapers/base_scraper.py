from abc import ABC, abstractmethod
import asyncio
import random
import os
from typing import List, Dict, Any
from playwright.async_api import async_playwright
from playwright_stealth import stealth_async
from config.config import settings

class BaseScraper(ABC):
    def __init__(self, platform_name: str):
        self.platform_name = platform_name
        self.user_data_dir = os.path.join(settings.PLAYWRIGHT_USER_DATA_DIR, platform_name)
        os.makedirs(self.user_data_dir, exist_ok=True)

    async def get_browser_context(self, playwright, headless: bool = None):
        """
        Inicializa e retorna um contexto de navegador persistente com stealth aplicado.
        Mantém os cookies/login no diretório correspondente da plataforma.
        """
        is_headless = settings.PLAYWRIGHT_HEADLESS if headless is None else headless
        
        # Argumentos do Chromium recomendados para evitar detecção
        context = await playwright.chromium.launch_persistent_context(
            user_data_dir=self.user_data_dir,
            headless=is_headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--window-size=1280,720"
            ],
            viewport={"width": 1280, "height": 720}
        )
        
        # Garante stealth na primeira página e nas futuras
        page = context.pages[0] if context.pages else await context.new_page()
        await stealth_async(page)
        
        context.on("page", lambda p: asyncio.create_task(stealth_async(p)))
        return context, page

    async def random_delay(self, min_sec: float = 1.0, max_sec: float = 4.0):
        """Gera um atraso aleatório simulando tempo de leitura humana"""
        delay = random.uniform(min_sec, max_sec)
        await asyncio.sleep(delay)

    async def human_type(self, page, selector: str, text: str, delay_min: int = 50, delay_max: int = 150):
        """Digita texto simulando a velocidade de digitação humana"""
        await page.focus(selector)
        for char in text:
            # Digita com pequeno atraso e jitter
            await page.keyboard.type(char, delay=random.randint(delay_min, delay_max))
            await asyncio.sleep(random.uniform(0.01, 0.05))

    @abstractmethod
    async def scrape_jobs(self) -> List[Dict[str, Any]]:
        """
        Método a ser implementado por cada scraper de plataforma específica.
        Deve retornar uma lista de dicionários contendo os dados brutos estruturados da vaga.
        """
        pass
