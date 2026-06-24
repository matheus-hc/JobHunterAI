import re
from openai import OpenAI
from pydantic import BaseModel, Field
from config.config import settings

class AnswerDraft(BaseModel):
    answer: str = Field(description="Resposta formulada em português para a pergunta do formulário da vaga.")
    confidence: str = Field(description="Nível de confiança da resposta: 'High' (seguro, segue regras estritas), 'Medium' (provável, deduzido do perfil) ou 'Low' (sensível, requer aprovação humana obrigatória).")
    rationale: str = Field(description="Explicação da decisão sobre a resposta e o nível de confiança.")

def draft_form_answer(question: str, user_rules: dict, user_profile: str) -> AnswerDraft:
    """
    Analisa uma pergunta específica de formulário, compara com as regras do usuário 
    e seu perfil profissional, gerando uma resposta draftada e nível de confiança.
    """
    if not settings.OPENAI_API_KEY:
        return get_fallback_answer(question, user_rules)

    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    
    prompt = f"""
Você é um assistente profissional inteligente que ajuda o candidato a preencher formulários de candidatura de emprego de forma honesta, segura e estratégica.
Seu objetivo é gerar uma resposta para a pergunta fornecida abaixo, respeitando rigorosamente as REGRAS DO USUÁRIO e usando as informações do PERFIL DO CANDIDATO.

--- PERGUNTA DO FORMULÁRIO ---
"{question}"

--- REGRAS E DIRETRIZES DO USUÁRIO (CRÍTICO) ---
{user_rules}

--- PERFIL DO CANDIDATO ---
{user_profile}

--- INSTRUÇÕES DE CONFIDÊNCIA ---
- Atribua "High": Se a resposta for puramente factual e estiver explicitada diretamente nas REGRAS (ex: pretensão salarial, nível de inglês, disponibilidade imediata, modelo de contratação PJ).
- Atribua "Medium": Se exigir alguma redação textual baseada nas experiências do perfil (ex: "Explique sua experiência com APIs" -> resposta sobre Flask/RESTful), desde que as competências existam comprovadamente no perfil.
- Atribua "Low": Se for uma pergunta muito aberta, subjetiva, sobre temas polêmicos, ou se a regra do usuário for omissa. Questões com confiança 'Low' serão revisadas obrigatoriamente pelo usuário.
"""

    try:
        completion = client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Você é um assistente técnico de triagem e preenchimento de formulários que responde em JSON estruturado."},
                {"role": "user", "content": prompt}
            ],
            response_format=AnswerDraft,
        )
        return completion.choices[0].message.parsed
    except Exception as e:
        print(f"Erro ao chamar OpenAI para responder à pergunta: {e}")
        return get_fallback_answer(question, user_rules)

def get_fallback_answer(question: str, user_rules: dict) -> AnswerDraft:
    """
    Fallback heurístico baseado em regex para responder a perguntas básicas caso a API da OpenAI não esteja disponível.
    """
    q_lower = question.lower()
    
    # 1. Pretensão Salarial
    if any(k in q_lower for k in ["salário", "salario", "pretensão", "pretensao", "quanto quer ganhar", "remuneração"]):
        ans = user_rules.get("default_answers", {}).get("pretensao_salarial")
        if not ans:
            salary_opt = user_rules.get("salary_expectation", {})
            ans = f"Minha pretensão salarial é de R$ {salary_opt.get('min', 8000)} a R$ {salary_opt.get('target', 10000)} PJ."
        return AnswerDraft(
            answer=ans,
            confidence="High",
            rationale="Identificado assunto de pretensão salarial. Resposta retirada das regras básicas do usuário."
        )
        
    # 2. Inglês
    if any(k in q_lower for k in ["inglês", "ingles", "english", "idioma"]):
        english = user_rules.get("english_level", "Intermediário")
        return AnswerDraft(
            answer=f"Meu nível de inglês é {english}. Tenho boa leitura técnica de documentação e escrita de código.",
            confidence="High",
            rationale="Identificado assunto de idiomas. Respondido com base no nível cadastrado."
        )

    # 3. Disponibilidade
    if any(k in q_lower for k in ["disponibilidade", "início", "inicio", "quando pode começar"]):
        avail = user_rules.get("availability", "Imediata")
        return AnswerDraft(
            answer=avail,
            confidence="High",
            rationale="Identificado assunto de disponibilidade de início."
        )
        
    # 4. Trabalho remoto / Localização
    if any(k in q_lower for k in ["remoto", "híbrido", "presencial", "onde reside", "localização", "morar", "juiz de fora"]):
        pref = user_rules.get("location_preference", "Remoto")
        return AnswerDraft(
            answer=f"Resido em Juiz de Fora - MG. Tenho preferência total por atuação {pref}.",
            confidence="High",
            rationale="Identificado assunto de localidade e modelo de trabalho."
        )

    # Default fallback: Exige revisão humana
    return AnswerDraft(
        answer="",
        confidence="Low",
        rationale="Pergunta complexa ou sem correspondência clara de palavra-chave. Requer digitação manual do usuário."
    )
