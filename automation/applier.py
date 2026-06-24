import os
import sys
import asyncio
from sqlalchemy.orm import Session
from playwright.async_api import async_playwright
from playwright_stealth import stealth_async

# Adiciona o diretório raiz do projeto ao path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.config import settings
from config.database import SessionLocal
from database.models import Job, Application

async def fill_gupy_form(page, application: Application):
    """
    Tenta preencher o formulário da Gupy de forma automática e inteligente.
    """
    print("[Playwright Worker] Detectado portal Gupy. Iniciando rotina de preenchimento...")
    
    # 1. Clicar no botão de Candidatar-se principal
    apply_btn = await page.query_selector("a:has-text('Candidatar-se'), button:has-text('Candidatar-se'), button:has-text('Envie seu currículo')")
    if apply_btn:
        print("[Playwright Worker] Clicando no botão 'Candidatar-se'...")
        await apply_btn.click()
        await asyncio.sleep(4)
        
    # Verificar se fomos redirecionados para a tela de login
    if "login" in page.url:
        print("[Playwright Worker] AVISO: Tela de login da Gupy detectada. Faça o login manualmente na janela aberta para o script prosseguir.")
        # Esperar até que o usuário logue e a URL mude de volta para a vaga/candidatura (máximo 5 minutos)
        for _ in range(60):
            if "login" not in page.url:
                print("[Playwright Worker] Login detectado. Prosseguindo...")
                await asyncio.sleep(3)
                break
            await asyncio.sleep(5)
            
    # 2. Fazer upload do Currículo Customizado
    if application.customized_cv_path and os.path.exists(application.customized_cv_path):
        print(f"[Playwright Worker] Fazendo upload do currículo customizado: {application.customized_cv_path}")
        try:
            # Gupy costuma usar inputs de arquivo padrão
            file_input = await page.query_selector("input[type='file']")
            if file_input:
                await file_input.set_input_files(application.customized_cv_path)
                print("[Playwright Worker] Currículo enviado com sucesso!")
                await asyncio.sleep(3)
        except Exception as e:
            print(f"[Playwright Worker] Erro ao fazer upload do currículo: {e}")
            
    # 3. Preencher perguntas adicionais do formulário
    answers = application.form_answers_json or {}
    for question_label, val in answers.items():
        answer_text = val.get("answer", "")
        if not answer_text:
            continue
            
        print(f"[Playwright Worker] Tentando responder: '{question_label}' -> '{answer_text}'")
        try:
            # Procurar elementos textareas ou inputs associados a perguntas que contêm o texto da questão
            # Ex: busca por campos próximos a labels com texto similar
            keyword = question_label.lower().split(" ")[0] # Palavra chave inicial (ex: pretensão, inglês)
            
            # Localizar inputs de texto associados
            inputs = await page.query_selector_all("input[type='text'], textarea, input[type='number']")
            for ipt in inputs:
                # Subir na árvore DOM para ver se o rótulo/pergunta está no mesmo bloco
                parent = await ipt.query_selector("xpath=ancestor::div[contains(@class, 'field') or contains(@class, 'control') or contains(@class, 'group')][position() <= 3]")
                if parent:
                    parent_text = await parent.inner_text()
                    if keyword in parent_text.lower():
                        await ipt.click()
                        # Limpa campo existente
                        await page.keyboard.press("Control+A")
                        await page.keyboard.press("Backspace")
                        await ipt.fill(answer_text)
                        print(f"[Playwright Worker] Campo correspondente a '{keyword}' preenchido.")
                        await asyncio.sleep(1)
                        break
        except Exception as e:
            print(f"[Playwright Worker] Erro ao preencher pergunta '{question_label}': {e}")
            
    print("[Playwright Worker] Formulário Gupy preenchido até onde foi possível.")


async def apply_to_job(job_id: str):
    """
    Função principal que roda o Playwright localmente abrindo a tela (headful).
    """
    db = SessionLocal()
    job = db.query(Job).filter(Job.id == job_id).first()
    application = db.query(Application).filter(Application.job_id == job_id).first()
    
    if not job or not application:
        print(f"[Playwright Worker] Erro: Vaga ou Candidatura {job_id} não encontrada no banco.")
        db.close()
        return
        
    job.status = "filling_in_progress"
    application.logs += f"\n[{datetime.now().strftime('%H:%M:%S')}] Iniciando preenchimento Playwright."
    db.commit()
    
    # Pasta persistente específica para a plataforma da vaga
    user_data_dir = os.path.join(settings.PLAYWRIGHT_USER_DATA_DIR, job.platform)
    os.makedirs(user_data_dir, exist_ok=True)
    
    async with async_playwright() as p:
        # Abrir o navegador em modo headful (visível) na máquina local
        print(f"[Playwright Worker] Abrindo navegador Chrome (headful) para preenchimento de vaga da plataforma: {job.platform}")
        context = await p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=False,  # Sempre abre com tela para Nível 2 local
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
            viewport={"width": 1280, "height": 720}
        )
        
        page = context.pages[0] if context.pages else await context.new_page()
        await stealth_async(page)
        
        try:
            print(f"[Playwright Worker] Navegando para URL da vaga: {job.url}")
            await page.goto(job.url, timeout=60000)
            await asyncio.sleep(5)
            
            # Executar rotinas específicas de preenchimento dependendo da plataforma
            if job.platform == "gupy":
                await fill_gupy_form(page, application)
            elif job.platform == "programathor":
                print("[Playwright Worker] Plataforma Programathor. Exibindo página da vaga para candidatura manual com seus dados...")
                # Programathor geralmente tem um formulário de texto para a cover letter se estiver logado
                cover_letter_box = await page.query_selector("textarea[name*='message'], textarea[id*='cover']")
                if cover_letter_box:
                    await cover_letter_box.fill(application.customized_cover_letter)
                    print("[Playwright Worker] Carta de apresentação preenchida na Programathor.")
            else:
                print(f"[Playwright Worker] Plataforma {job.platform} não possui preenchimento automatizado específico estruturado.")
                print("[Playwright Worker] O navegador foi aberto na URL exata da vaga para você concluir o processo manualmente com facilidade.")
                
            # Log de conclusão do script
            application.logs += f"\n[{datetime.now().strftime('%H:%M:%S')}] Preenchimento automatizado concluído. Aguardando envio final pelo usuário no navegador."
            job.status = "applied"
            db.commit()
            
            # Manter a janela aberta por um tempo longo para que o usuário revise e clique em enviar
            print("\n" + "="*80)
            print("AUTOMACÃO CONCLUÍDA COM SUCESSO!")
            print("O navegador ficará aberto para que você faça a revisão final na tela e clique em ENVIAR.")
            print("Feche a janela do navegador manualmente quando concluir a candidatura.")
            print("="*80 + "\n")
            
            # Manter rodando enquanto a página/navegador estiver ativa
            while len(context.pages) > 0:
                await asyncio.sleep(2)
                
        except Exception as e:
            print(f"[Playwright Worker] Erro durante a automação Playwright: {e}")
            application.logs += f"\n[{datetime.now().strftime('%H:%M:%S')}] Erro na automação: {str(e)}"
            job.status = "approved_l1" # Reseta o status para permitir tentar novamente
            db.commit()
        finally:
            # Tenta fechar o contexto de forma limpa caso o usuário não tenha fechado
            try:
                await context.close()
            except:
                pass
            
    db.close()

def apply_to_job_background(job_id: str):
    """
    Função síncrona para servir de ponte para o BackgroundTasks do FastAPI.
    """
    asyncio.run(apply_to_job(job_id))
