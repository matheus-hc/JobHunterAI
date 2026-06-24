import os
import sys
import asyncio
from datetime import datetime
from typing import List
from fastapi import FastAPI, Request, Depends, Form, BackgroundTasks, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import desc

# Adiciona o diretório raiz do projeto ao path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.config import settings
from config.database import get_db, engine, SessionLocal
from database.models import Base, User, Job, Application
from database.setup import seed_user_data
from scrapers import SCRAPERS
from engine.alignment import evaluate_alignment
from engine.tailor import tailor_profile, generate_pdf_cv, TailoredProfileResult, TailoredExperience
from engine.question_handler import draft_form_answer

app = FastAPI(title="JobHunterAI - Painel de Controle")

# Criar pastas estáticas e templates se não existirem
os.makedirs("dashboard/templates", exist_ok=True)
os.makedirs("dashboard/static", exist_ok=True)

templates = Jinja2Templates(directory="dashboard/templates")
app.mount("/static", StaticFiles(directory="dashboard/static"), name="static")

# Estado de progresso global (para feedbacks visuais no painel)
GLOBAL_STATUS = {
    "scrapers_running": False,
    "scrapers_last_run": None,
    "analysis_running": False,
    "analysis_last_run": None,
    "message": ""
}

@app.on_event("startup")
def startup_event():
    # Inicializa o banco de dados e as tabelas na inicialização do servidor
    print("Inicializando banco de dados no startup do FastAPI...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_user_data(db)
    finally:
        db.close()

# ----------------- BACKGROUND WORKERS -----------------

async def run_scrapers_background():
    global GLOBAL_STATUS
    if GLOBAL_STATUS["scrapers_running"]:
        return
        
    GLOBAL_STATUS["scrapers_running"] = True
    GLOBAL_STATUS["message"] = "Coleta de vagas em andamento..."
    
    db = SessionLocal()
    total_new_jobs = 0
    
    try:
        # Rodar scrapers de cada plataforma registrada
        for name, scraper_class in SCRAPERS.items():
            print(f"Iniciando coleta para a plataforma: {name}")
            scraper = scraper_class()
            try:
                scraped_jobs = await scraper.scrape_jobs()
                print(f"Plataforma {name} retornou {len(scraped_jobs)} vagas.")
                
                # Inserir no banco caso não existam
                for job_data in scraped_jobs:
                    # Checar duplicata
                    exists = db.query(Job).filter(
                        Job.platform == name,
                        Job.platform_job_id == job_data["platform_job_id"]
                    ).first()
                    
                    if not exists:
                        new_job = Job(
                            platform=name,
                            platform_job_id=job_data["platform_job_id"],
                            title=job_data["title"],
                            company=job_data["company"],
                            url=job_data["url"],
                            description=job_data["description"],
                            location=job_data.get("location"),
                            salary_range=job_data.get("salary_range"),
                            status="scraped"
                        )
                        db.add(new_job)
                        total_new_jobs += 1
                db.commit()
            except Exception as e:
                print(f"Erro ao executar scraper {name}: {e}")
                
        GLOBAL_STATUS["scrapers_last_run"] = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        GLOBAL_STATUS["message"] = f"Coleta finalizada! {total_new_jobs} novas vagas encontradas."
    except Exception as e:
        GLOBAL_STATUS["message"] = f"Erro na coleta: {str(e)}"
    finally:
        db.close()
        GLOBAL_STATUS["scrapers_running"] = False


async def run_analysis_background():
    global GLOBAL_STATUS
    if GLOBAL_STATUS["analysis_running"]:
        return
        
    GLOBAL_STATUS["analysis_running"] = True
    GLOBAL_STATUS["message"] = "Análise de aderência e customização em andamento..."
    
    db = SessionLocal()
    try:
        user = db.query(User).first()
        if not user:
            GLOBAL_STATUS["message"] = "Erro: Nenhum perfil de usuário cadastrado."
            return
            
        # Vagas que acabaram de ser coletadas e não foram analisadas
        pending_jobs = db.query(Job).filter(Job.status == "scraped").all()
        print(f"Encontradas {len(pending_jobs)} vagas pendentes para análise de IA.")
        
        for job in pending_jobs:
            print(f"Analisando alinhamento para: {job.title} na {job.company}")
            # 1. Avaliar Aderência
            alignment = evaluate_alignment(
                user_profile=user.base_profile_markdown,
                job_title=job.title,
                job_company=job.company,
                job_description=job.description
            )
            
            job.alignment_score = alignment.score
            job.alignment_rationale = alignment.rationale
            
            # 2. Se a aderência for boa, faz customização (Nível 1)
            if alignment.score >= settings.ALIGNMENT_THRESHOLD:
                print(f"Aderência alta ({alignment.score}%). Gerando currículo customizado e carta...")
                tailored = tailor_profile(
                    user_profile=user.base_profile_markdown,
                    job_title=job.title,
                    job_company=job.company,
                    job_description=job.description
                )
                
                # Salvar PDF do currículo customizado
                pdf_filename = f"{job.id}_cv.pdf"
                pdf_path = os.path.join(settings.CV_OUTPUT_DIR, pdf_filename)
                generate_pdf_cv(tailored, pdf_path)
                
                # Gerar respostas do formulário baseadas nas regras
                form_questions = [
                    "Pretensão Salarial",
                    "Nível de Inglês",
                    "Disponibilidade para início",
                    "Modelo de trabalho desejado (Remoto/Híbrido/Presencial)"
                ]
                
                answers = {}
                for question in form_questions:
                    ans_draft = draft_form_answer(question, user.rules_json, user.base_profile_markdown)
                    answers[question] = {
                        "answer": ans_draft.answer,
                        "confidence": ans_draft.confidence,
                        "rationale": ans_draft.rationale
                    }
                
                # Criar registro de candidatura associado
                app_entry = Application(
                    job_id=job.id,
                    customized_cv_path=pdf_path,
                    customized_cover_letter=tailored.cover_letter,
                    form_answers_json=answers,
                    logs="Currículo customizado e carta de apresentação gerados com sucesso."
                )
                db.add(app_entry)
                job.status = "analyzed"
            else:
                print(f"Aderência baixa ({alignment.score}%). Marcando vaga como ignorada.")
                job.status = "skipped"
                
            db.commit()
            
        GLOBAL_STATUS["analysis_last_run"] = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        GLOBAL_STATUS["message"] = "Análise e triagem de IA finalizadas com sucesso!"
    except Exception as e:
        GLOBAL_STATUS["message"] = f"Erro na análise de IA: {str(e)}"
    finally:
        db.close()
        GLOBAL_STATUS["analysis_running"] = False

# ----------------- ROTAS WEB HTTP -----------------

@app.get("/", response_class=HTMLResponse)
def index(request: Request, db: Session = Depends(get_db)):
    # Listar vagas ordenadas por score de alinhamento decrescente
    jobs = db.query(Job).order_by(desc(Job.alignment_score), desc(Job.scraped_at)).all()
    user = db.query(User).first()
    
    # Contadores de status
    stats = {
        "total": len(jobs),
        "analyzed": db.query(Job).filter(Job.status == "analyzed").count(),
        "approved": db.query(Job).filter(Job.status == "approved_l1").count(),
        "applied": db.query(Job).filter(Job.status == "applied").count(),
        "skipped": db.query(Job).filter(Job.status == "skipped").count(),
    }
    
    return templates.TemplateResponse(
        "index.html", 
        {
            "request": request, 
            "jobs": jobs, 
            "user": user, 
            "stats": stats, 
            "global_status": GLOBAL_STATUS
        }
    )

@app.post("/run-scrapers")
def trigger_scrapers(background_tasks: BackgroundTasks):
    if GLOBAL_STATUS["scrapers_running"]:
        raise HTTPException(status_code=400, detail="Coleta de vagas já está rodando.")
    background_tasks.add_task(run_scrapers_background)
    return RedirectResponse(url="/", status_code=303)

@app.post("/run-analysis")
def trigger_analysis(background_tasks: BackgroundTasks):
    if GLOBAL_STATUS["analysis_running"]:
        raise HTTPException(status_code=400, detail="Triagem de IA já está rodando.")
    background_tasks.add_task(run_analysis_background)
    return RedirectResponse(url="/", status_code=303)

@app.get("/jobs/{job_id}/review", response_class=HTMLResponse)
def review_job(job_id: str, request: Request, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Vaga não encontrada")
        
    application = db.query(Application).filter(Application.job_id == job_id).first()
    user = db.query(User).first()
    
    return templates.TemplateResponse(
        "review.html", 
        {
            "request": request, 
            "job": job, 
            "application": application,
            "user": user
        }
    )

@app.post("/jobs/{job_id}/save-review")
def save_review(
    job_id: str,
    cover_letter: str = Form(...),
    # Capturar dinamicamente as respostas das perguntas do formulário
    request: Request,
    db: Session = Depends(get_db)
):
    job = db.query(Job).filter(Job.id == job_id).first()
    application = db.query(Application).filter(Application.job_id == job_id).first()
    
    if not job or not application:
        raise HTTPException(status_code=404, detail="Candidatura não encontrada")
        
    # Processar dados do formulário para salvar as respostas editadas pelo usuário
    form_data = asyncio.run(request.form())
    answers = {}
    
    # Reconstrói o JSON de respostas com os valores editados na tela
    old_answers = application.form_answers_json or {}
    for key, val in old_answers.items():
        field_name = f"question_{key}"
        user_answer = form_data.get(field_name, val.get("answer", ""))
        answers[key] = {
            "answer": user_answer,
            "confidence": "High", # Uma vez revisada pelo usuário, a confiança é High
            "rationale": "Validada e editada manualmente pelo usuário."
        }
        
    application.customized_cover_letter = cover_letter
    application.form_answers_json = answers
    job.status = "approved_l1"
    db.commit()
    
    print(f"Candidatura do Job {job.title} revisada e salva (Status: approved_l1)")
    return RedirectResponse(url="/", status_code=303)

@app.get("/jobs/{job_id}/cv.pdf")
def get_cv_pdf(job_id: str, db: Session = Depends(get_db)):
    application = db.query(Application).filter(Application.job_id == job_id).first()
    if not application or not application.customized_cv_path:
        raise HTTPException(status_code=404, detail="PDF do currículo não encontrado")
        
    path = application.customized_cv_path
    if os.path.exists(path):
        return FileResponse(path, media_type="application/pdf", filename=f"Matheus_Campos_CV.pdf")
    raise HTTPException(status_code=404, detail="Arquivo PDF físico não encontrado no servidor")

@app.post("/jobs/{job_id}/skip")
def skip_job(job_id: str, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if job:
        job.status = "skipped"
        db.commit()
    return RedirectResponse(url="/", status_code=303)

@app.post("/jobs/{job_id}/apply")
def trigger_apply(job_id: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Vaga não encontrada")
        
    from automation.applier import apply_to_job_background
    background_tasks.add_task(apply_to_job_background, job_id)
    return RedirectResponse(url=f"/jobs/{job_id}/review", status_code=303)

