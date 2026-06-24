import sys
import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import psycopg2

# Adicionar o diretório raiz do projeto ao path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.config import settings
from database.models import Base, User

# Conexão base para verificar/criar o banco
def create_db_if_not_exists():
    db_url = settings.DATABASE_URL
    # Separar a URL de conexão para conectar ao banco genérico 'postgres' inicialmente
    base_url, db_name = db_url.rsplit('/', 1)
    
    # Se houver parâmetros de query (?...) na URL, remover para a verificação básica
    if '?' in db_name:
        db_name = db_name.split('?')[0]
        
    print(f"Conectando ao PostgreSQL básico para verificar o banco '{db_name}'...")
    
    try:
        # Tenta conectar no banco de manutenção padrão 'postgres'
        conn = psycopg2.connect(f"{base_url}/postgres")
        conn.autocommit = True
        cursor = conn.cursor()
        
        # Verifica se o banco já existe
        cursor.execute(f"SELECT 1 FROM pg_catalog.pg_database WHERE datname = '{db_name}';")
        exists = cursor.fetchone()
        
        if not exists:
            print(f"Banco '{db_name}' não existe. Criando...")
            cursor.execute(f"CREATE DATABASE {db_name};")
            print(f"Banco '{db_name}' criado com sucesso!")
        else:
            print(f"Banco '{db_name}' já existe.")
            
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Erro ao verificar/criar o banco de dados: {e}")
        print("Certifique-se de que o PostgreSQL está rodando localmente e que as credenciais no .env estão corretas.")
        sys.exit(1)

def seed_user_data(session):
    # Verificar se já existe um usuário
    existing_user = session.query(User).first()
    if existing_user:
        print("Usuário Matheus Campos já existe no banco.")
        return

    print("Inserindo dados de perfil base de Matheus Campos...")

    base_profile = """# Matheus Henrique Campos
**Desenvolvedor Python | QA | Engenheiro de Software**
* Juiz de Fora – MG
* linkedin.com/in/matheus-hcampos/
* camposmatheus1996@gmail.com
* +55 (32) 98854-3187

## Resumo Profissional
Profissional autodidata e orientado a resultados, com sólida experiência no ciclo completo de desenvolvimento de software — da concepção à entrega em produção. Atuando desde o início no sistema corporativo de Business Plan (Plano de Negócio) da Global Hitss, impactando mais de 200 usuários internos.
Forte domínio de Python (Flask), React, Docker, Jenkins, APIs RESTful e integrações seguras.
Capacidade comprovada de traduzir regras de negócio complexas em soluções escaláveis e seguras. Valoriza a clareza, a rastreabilidade e o trabalho em equipe com foco em entrega contínua.

## Experiência Profissional
### Global Hitss — Engenheiro de Software / QA (2022 – Atual)
* Participação desde o início no desenvolvimento do sistema corporativo de Business Plan, utilizado atualmente por ~200 funcionários internos.
* Desenvolvimento backend com Python + Flask e frontend em React, seguindo arquitetura modular e práticas de Clean Code.
* Criação e manutenção de APIs RESTful para integração com ferramentas internas.
* Implementação de controle de acesso com 5 níveis, garantindo segregação segura e dinâmica de permissões.
* Dockerização completa do ambiente (Produção, Homologação e QA), automatizando o ciclo de build, testes e deploy com Jenkins Pipeline.
* Implementação de sistema de notificações internas e por e-mail para eventos críticos.
* Garantia de conformidade legal em cálculos tributários e sensíveis, com regras atualizadas conforme legislação vigente.
* Geração e envio automático de relatórios empresariais em PDF ao fim de cada etapa do processo.
* Colaboração contínua em metodologia ágil (Scrum) com uso intensivo de JIRA e code reviews.

### Freelancer — Projetos com IA e Chatbots (2023 – Atual)
* **Dra. Clara Chatbot**: Assistente médica virtual integrada ao Google Calendar, capaz de agendar, confirmar e remarcar consultas automaticamente.
* **Sirius Chatbot**: Sistema de atendimento automatizado com validação de CNPJ e envio de mensagens personalizadas via WhatsApp API (Twilio).
* **Gelado Chatbot**: Solução de atendimento e marketing automatizado para loja de bebidas, com integração de catálogo e resposta inteligente de pedidos.
* **Stack**: Python, Flask, OpenAI API, Twilio, Render, SQLite, Git, Clean Architecture. Soluções em produção com clientes reais, demonstrando escalabilidade e personalização.

## Formação Acadêmica
* Engenharia de Software — Uniacademia

## Competências Técnicas
* **Linguagens**: Python, JavaScript (React), SQL
* **Frameworks**: Flask, React, Pytest
* **DevOps**: Docker, Jenkins, GitHub Actions, versionamento Git
* **Banco de Dados**: PostgreSQL, MySQL, SQLite
* **Metodologias**: Scrum, CI/CD, TDD, Code Review
* **APIs e Integrações**: RESTful, Webhooks, Twilio, OpenAI API

## Soft Skills
* Autodidata e curioso por natureza — aprende novas tecnologias de forma independente.
* Foco em resultados e clareza de processos.
* Espírito de equipe e valores familiares fortes — acredita que bons produtos nascem de boas pessoas.

## Idiomas
* **Português**: Nativo
* **Inglês**: Intermediário (B1/B2) — leitura técnica, escrita objetiva, conversação em contexto profissional.
"""

    rules = {
        "salary_expectation": {
            "min": 7000.00,
            "target": 9500.00,
            "currency": "BRL",
            "type": "PJ"
        },
        "availability": "Imediata para início remoto. Se necessário aviso prévio para projetos freelancer ativos, combinamos um prazo de 5 a 10 dias.",
        "english_level": "Intermediário (B1/B2) - Leitura técnica excelente de documentação, escrita objetiva e conversação em contexto profissional diário.",
        "location_preference": "Remoto (preferência total) ou híbrido em Juiz de Fora - MG.",
        "default_answers": {
            "pretensao_salarial": "Minha pretensão salarial gira em torno de R$ 8.000,00 a R$ 10.000,00 PJ, a depender do escopo e desafios do projeto, aberta a negociações.",
            "experiencia_python": "Possuo sólida experiência backend com Python (Flask), construindo APIs RESTful seguras, integrações com IA (OpenAI API) e automação de processos. Trabalho focado em modularidade e Clean Code.",
            "experiencia_qa": "Tenho forte background em QA, com foco na escrita de testes de integração e unitários usando Pytest, deploy contínuo em Jenkins e manutenção de ambientes homologados em containers Docker.",
            "trabalho_remoto": "Trabalho remotamente há mais de 3 anos. Utilizo metodologias ágeis (Scrum), comunicação assíncrona transparente via Slack/Teams e controle de tarefas integrado no Jira."
        }
    }

    user = User(
        full_name="Matheus Henrique Campos",
        email="camposmatheus1996@gmail.com",
        phone="+55 (32) 98854-3187",
        base_profile_markdown=base_profile,
        salary_min=7000.00,
        salary_target=9500.00,
        english_level="Intermediate (B1/B2)",
        availability="Immediate",
        location_preference="Remote",
        rules_json=rules
    )

    session.add(user)
    session.commit()
    print("Perfil de Matheus Campos cadastrado com sucesso!")

def main():
    create_db_if_not_exists()
    
    # Criar tabelas usando SQLAlchemy
    engine = create_engine(settings.DATABASE_URL)
    print("Criando tabelas no banco de dados...")
    Base.metadata.create_all(engine)
    print("Tabelas criadas com sucesso!")
    
    # Criar sessão e rodar seed
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        seed_user_data(session)
    finally:
        session.close()

if __name__ == "__main__":
    main()
