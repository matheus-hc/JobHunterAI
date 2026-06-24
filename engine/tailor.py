import os
from typing import List
from openai import OpenAI
from pydantic import BaseModel, Field
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from config.config import settings

# Estrutura de dados para o perfil customizado gerado por IA
class TailoredExperience(BaseModel):
    company: str
    role: str
    period: str
    bullets: List[str] = Field(description="Responsabilidades e entregas reais adaptadas para a vaga, sem criar mentiras.")

class TailoredProfileResult(BaseModel):
    full_name: str
    subtitle: str
    contact_info: List[str] = Field(description="Lista de informações de contato (e-mail, telefone, local, linkedin).")
    summary: str = Field(description="Resumo profissional customizado e persuasivo focando nas dores da vaga.")
    skills: List[str] = Field(description="Competências técnicas e metodológicas mais importantes destacadas para a vaga.")
    experience: List[TailoredExperience]
    education: str = Field(description="Grau e universidade.")
    languages: str = Field(description="Níveis de idiomas detalhados.")
    cover_letter: str = Field(description="Carta de apresentação personalizada e persuasiva em português.")

def generate_pdf_cv(profile: TailoredProfileResult, output_path: str):
    """
    Compila o perfil customizado em um arquivo PDF ATS-friendly de 1 página.
    """
    # Garantir que o diretório de destino existe
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )
    
    story = []
    styles = getSampleStyleSheet()
    
    # Configuração de Estilos Visuais para o PDF (Cores elegantes e legíveis)
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#0F0F1A'), # Deep space black
        alignment=0,
        spaceAfter=3
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        textColor=colors.HexColor('#7C3AED'), # Violeta elegante
        spaceAfter=5
    )
    
    contact_style = ParagraphStyle(
        'DocContact',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#4B5563'), # Gray
        spaceAfter=10
    )
    
    section_heading = ParagraphStyle(
        'DocHeading',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11.5,
        leading=14,
        textColor=colors.HexColor('#0F0F1A'),
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#1F2937'),
        spaceAfter=6
    )
    
    bullet_style = ParagraphStyle(
        'DocBullet',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12.5,
        textColor=colors.HexColor('#1F2937'),
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=3
    )
    
    # 1. Cabeçalho Principal (Nome e Cargo)
    story.append(Paragraph(profile.full_name, title_style))
    story.append(Paragraph(profile.subtitle, subtitle_style))
    
    # Informações de contato em linha única
    contact_text = "  |  ".join(profile.contact_info)
    story.append(Paragraph(contact_text, contact_style))
    
    # Linha divisória fina
    divider = Spacer(1, 1)
    story.append(divider)
    
    # 2. Resumo Profissional
    story.append(Paragraph("Resumo Profissional", section_heading))
    story.append(Paragraph(profile.summary, body_style))
    
    # 3. Competências Técnicas
    story.append(Paragraph("Competências Técnicas", section_heading))
    skills_text = ", ".join(profile.skills)
    story.append(Paragraph(skills_text, body_style))
    
    # 4. Experiência Profissional
    story.append(Paragraph("Experiência Profissional", section_heading))
    for exp in profile.experience:
        exp_header = f"<b>{exp.company}</b> — {exp.role} <font color='#6B7280'>({exp.period})</font>"
        story.append(Paragraph(exp_header, body_style))
        for bullet in exp.bullets:
            story.append(Paragraph(f"• {bullet}", bullet_style))
        story.append(Spacer(1, 3))
        
    # 5. Formação Acadêmica
    story.append(Paragraph("Formação Acadêmica", section_heading))
    story.append(Paragraph(profile.education, body_style))
    
    # 6. Idiomas
    story.append(Paragraph("Idiomas", section_heading))
    story.append(Paragraph(profile.languages, body_style))
    
    doc.build(story)
    print(f"PDF gerado com sucesso em: {output_path}")

def tailor_profile(user_profile: str, job_title: str, job_company: str, job_description: str) -> TailoredProfileResult:
    """
    Chama a OpenAI para customizar o perfil e gerar uma carta de apresentação em JSON estruturado.
    """
    # Fallback caso a chave da OpenAI não esteja definida
    if not settings.OPENAI_API_KEY:
        print("Aviso: Chave OpenAI ausente. Utilizando perfil padrão estático.")
        return get_fallback_profile()
        
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    
    prompt = f"""
Você é um especialista em recrutamento e recolocação de profissionais de tecnologia.
Seu objetivo é personalizar as informações profissionais do candidato abaixo para focar nas necessidades específicas de uma vaga.

--- REGRAS CRÍTICAS ---
1. NÃO invente novas empresas, diplomas, tecnologias, projetos ou cargos que o candidato não possui.
2. Use APENAS os fatos presentes no perfil do candidato, mas você pode reescrever as descrições (bullet points) destacando o uso das tecnologias solicitadas pela vaga.
3. Se a vaga pedir Python, Docker e PostgreSQL, certifique-se de que os projetos passados focam nessas competências em primeiro plano.
4. Gere uma carta de apresentação curta (3-4 parágrafos), direta ao ponto, com tom profissional, direcionada para a empresa contratante.

--- PERFIL ORIGINAL DO CANDIDATO ---
{user_profile}

--- INFORMAÇÕES DA VAGA ---
Título: {job_title}
Empresa: {job_company}
Descrição:
{job_description}
"""

    try:
        completion = client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Você é um assistente de carreira inteligente especialista em estruturação de perfis técnicos para ATS em JSON."},
                {"role": "user", "content": prompt}
            ],
            response_format=TailoredProfileResult,
        )
        return completion.choices[0].message.parsed
    except Exception as e:
        print(f"Erro ao chamar OpenAI para customização: {e}")
        return get_fallback_profile()

def get_fallback_profile() -> TailoredProfileResult:
    """
    Retorna os dados originais estruturados do Matheus Campos caso a OpenAI falhe ou esteja sem chave.
    """
    return TailoredProfileResult(
        full_name="Matheus Henrique Campos",
        subtitle="Desenvolvedor Python | QA | Engenheiro de Software",
        contact_info=[
            "Juiz de Fora – MG",
            "camposmatheus1996@gmail.com",
            "+55 (32) 98854-3187",
            "linkedin.com/in/matheus-hcampos/"
        ],
        summary=(
            "Profissional autodidata e orientado a resultados, com sólida experiência no ciclo completo "
            "de desenvolvimento de software — da concepção à entrega em produção. Forte domínio de Python (Flask), "
            "React, Docker, Jenkins, APIs RESTful e integrações seguras."
        ),
        skills=["Python", "Flask", "React", "JavaScript", "Docker", "Jenkins", "PostgreSQL", "APIs RESTful", "QA", "GitHub Actions", "Scrum"],
        experience=[
            TailoredExperience(
                company="Global Hitss",
                role="Engenheiro de Software / QA",
                period="2022 – Atual",
                bullets=[
                    "Desenvolvimento backend de sistema de Business Plan com Python + Flask e frontend com React.",
                    "Dockerização completa do ambiente (Produção, Homologação e QA) e CI/CD com Jenkins.",
                    "Criação e manutenção de APIs RESTful integradas a múltiplos microsserviços.",
                    "Implementação de controle de acessos em 5 níveis e geração de relatórios automatizados em PDF."
                ]
            ),
            TailoredExperience(
                company="Freelancer",
                role="Projetos com IA e Chatbots",
                period="2023 – Atual",
                bullets=[
                    "Dra. Clara Chatbot: Assistente médica virtual integrada ao Google Calendar.",
                    "Sirius Chatbot: Automação de atendimento corporativo com WhatsApp API e validação de CNPJ.",
                    "Gelado Chatbot: Atendimento inteligente integrado a catálogo de bebidas.",
                    "Uso ativo da OpenAI API, Twilio, Flask e SQLite em ambientes de produção real."
                ]
            )
        ],
        education="Engenharia de Software — Uniacademia",
        languages="Português: Nativo | Inglês: Intermediário (B1/B2)",
        cover_letter=(
            "Prezada equipe de recrutamento,\n\n"
            "Gostaria de manifestar meu forte interesse nas oportunidades de desenvolvimento em sua empresa. "
            "Com experiência sólida no ecossistema Python (Flask), banco de dados PostgreSQL e conteinerização com Docker, "
            "tenho atuado na criação de APIs robustas e no preenchimento de fluxos integrados a inteligências artificiais.\n\n"
            "Fico à disposição para uma conversa detalhada sobre como minhas experiências podem contribuir com o time."
        )
    )
