from openai import OpenAI
from pydantic import BaseModel, Field
from config.config import settings

class AlignmentResult(BaseModel):
    score: int = Field(description="Pontuação de aderência entre 0 e 100", ge=0, le=100)
    rationale: str = Field(description="Breve justificativa em português explicando a pontuação, citando pontos de compatibilidade e possíveis atritos ou pré-requisitos ausentes.")

def evaluate_alignment(user_profile: str, job_title: str, job_company: str, job_description: str) -> AlignmentResult:
    """
    Usa a API da OpenAI para comparar o perfil profissional em markdown do usuário 
    com os detalhes de uma vaga e retornar um score e uma justificativa.
    """
    if not settings.OPENAI_API_KEY:
        print("Aviso: OPENAI_API_KEY não configurada no arquivo .env. Usando avaliação padrão.")
        return AlignmentResult(
            score=50, 
            rationale="Chave de API da OpenAI não configurada no arquivo .env. Pulando análise automática."
        )

    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    
    prompt = f"""
Você é um recrutador técnico de TI especializado e muito criterioso.
Seu objetivo é avaliar a aderência (fit técnico e cultural) de um candidato para a vaga abaixo.

--- PERFIL COMPLETO DO CANDIDATO ---
{user_profile}

--- INFORMAÇÕES DA VAGA ---
Título: {job_title}
Empresa: {job_company}
Descrição da Vaga:
{job_description}

--- REGRAS DE AVALIAÇÃO ---
1. Analise se as linguagens de programação, frameworks e ferramentas que o candidato domina são compatíveis com os exigidos.
2. Avalie a senioridade exigida (Júnior, Pleno, Sênior, Staff) e a senioridade demonstrada no perfil do candidato.
3. Identifique pontos de atrito impeditivos (ex: vaga 100% presencial em cidade distante, exigência de inglês avançado se o candidato tem intermediário, etc.).
4. O score deve ser realista:
   - Acima de 80: Excelente match técnico e de preferências.
   - De 65 a 80: Bom match, mas com algumas lacunas técnicas ou pequenas divergências.
   - Abaixo de 65: Incompatibilidade em requisitos chave (ex: tecnologia principal errada, modelo de trabalho incompatível, etc.).
"""

    try:
        completion = client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Você é um recrutador técnico sênior responsável por triagem estruturada de vagas em JSON."},
                {"role": "user", "content": prompt}
            ],
            response_format=AlignmentResult,
        )
        return completion.choices[0].message.parsed
    except Exception as e:
        print(f"Erro ao chamar a OpenAI para avaliação de alinhamento: {e}")
        return AlignmentResult(
            score=0, 
            rationale=f"Falha técnica na API de IA ao calcular aderência: {str(e)}"
        )
