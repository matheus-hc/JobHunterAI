from scrapers.linkedin import LinkedinScraper
from scrapers.indeed import IndeedScraper
from scrapers.gupy import GupyScraper
from scrapers.catho import CathoScraper
from scrapers.remotar import RemotarScraper
from scrapers.programathor import ProgramathorScraper

# Dicionário de registro contendo todos os scrapers de vagas
SCRAPERS = {
    "linkedin": LinkedinScraper,
    "indeed": IndeedScraper,
    "gupy": GupyScraper,
    "catho": CathoScraper,
    "remotar": RemotarScraper,
    "programathor": ProgramathorScraper
}
