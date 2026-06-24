# JobHunterAI 🚀

O **JobHunterAI** é um sistema inteligente e automatizado para busca, triagem de vagas de emprego (LinkedIn, Gupy, Remotar, Programathor) e candidatura semi-automática (Nível 1 e Nível 2), feito sob medida para desenvolvedores.

O sistema compara vagas de emprego em tempo real com seu perfil profissional usando Inteligência Artificial (OpenAI), reescreve seu currículo de forma personalizada em um arquivo PDF ATS-friendly de uma página, redige cartas de apresentação específicas e preenche formulários abrindo uma janela física do navegador na sua máquina para auditoria e envio final.

---

## 🛠️ Requisitos Prévios

1. **Python 3.11** ou superior instalado em seu sistema operacional.
2. **PostgreSQL** instalado (você mencionou a versão 18.4 ou superior instalada na máquina) ou Docker para rodar o banco.
3. Uma **OpenAI API Key** (chave para habilitar a inteligência de triagem e customização).

---

## ⚙️ Guia de Configuração e Execução Local

Como você prefere que o navegador abra fisicamente na sua tela para acompanhar a candidatura e fazer o clique de envio (Nível 2), **a melhor estratégia é rodar o aplicativo Python diretamente na sua máquina host (local)**.

Aqui está o passo a passo para configurar o ambiente:

### 1. Criar e Ativar Ambiente Virtual (venv)
Abra o seu terminal (PowerShell ou Command Prompt) na pasta do projeto e digite:

```powershell
# Criar ambiente virtual
python -m venv venv

# Ativar ambiente virtual (PowerShell no Windows)
.\venv\Scripts\Activate.ps1

# Ativar ambiente virtual (Command Prompt no Windows)
.\venv\Scripts\activate.bat
```

### 2. Instalar Dependências do Python
Com o ambiente virtual ativo, instale os pacotes necessários listados no `requirements.txt`:

```powershell
pip install -r requirements.txt
```

### 3. Instalar o Navegador Playwright
O Playwright precisa do motor Chromium baixado localmente para simular o navegador:

```powershell
playwright install chromium
```

### 4. Configurar as Variáveis de Ambiente (`.env`)
Abra o arquivo `.env` gerado na raiz do projeto e configure:
* **`DATABASE_URL`**: Insira a senha do seu PostgreSQL local.
  * *Exemplo*: `postgresql://postgres:SUA_SENHA_AQUI@localhost:5432/jobhunter_db`
* **`OPENAI_API_KEY`**: Insira sua chave de API gerada na plataforma da OpenAI (`sk-...`).
* **`PLAYWRIGHT_HEADLESS`**: Mantenha como `false` para que você veja a janela do navegador abrindo na tela.

---

## 🚀 Como Iniciar o Sistema

### Passo 1: Inicializar o Banco de Dados (Opcional)
Seu banco de dados será inicializado automaticamente na primeira inicialização do servidor. Se você quiser rodar o script manualmente para testar a conexão com o PostgreSQL, execute:

```powershell
python database/setup.py
```
*Esse script criará o banco `jobhunter_db`, as tabelas e adicionará o seu perfil profissional (carregado a partir do seu currículo) e suas regras padrão.*

### Passo 2: Executar o Servidor FastAPI (Painel de Controle)
Inicie o servidor de desenvolvimento com o Uvicorn:

```powershell
uvicorn dashboard.main:app --reload
```

### Passo 3: Acessar a Interface Web
Abra o seu navegador de preferência e acesse:
👉 **[http://localhost:8000](http://localhost:8000)**

---

## 🐳 Alternativa Híbrida: Usar PostgreSQL via Docker + App Local

Se você não quiser configurar ou gerenciar o serviço do PostgreSQL local na sua máquina, você pode subir apenas o contêiner do banco de dados no Docker Compose e rodar o app Python localmente na máquina host.

1. Altere o `.env` para usar as credenciais padrão do docker-compose:
   `DATABASE_URL=postgresql://jobhunter:jobhunter_password@localhost:5432/jobhunter_db`
2. Suba o container do banco:
   ```powershell
   docker-compose up -d db
   ```
3. Rode o app localmente com uvicorn conforme o passo a passo anterior.

---

## 📊 Fluxo de Uso do Painel

1. **Coleta**: No painel principal, clique em **🚀 Iniciar Coleta (Scrapers)**. Os robôs varrerão as plataformas em segundo plano e alimentarão seu feed de vagas no painel.
2. **Triagem por IA**: Clique em **🧠 Executar Análise de IA**. O sistema enviará cada vaga pendente para a OpenAI, que calculará a aderência (0-100) baseando-se nas regras e no seu perfil professional.
3. **Revisão (Nível 1)**: As vagas com aderência acima de 75% aparecerão pendentes para revisão. Clique em **✏️ Revisar Vaga**.
   - Baixe o PDF do currículo customizado que a IA gerou especificamente para aquela vaga.
   - Ajuste o texto da carta de apresentação pré-redigida.
   - Verifique e ajuste as respostas sugeridas para os formulários dinâmicos da vaga (as respostas que a IA teve menos confiança estarão destacadas em amarelo/vermelho).
   - Clique em **💾 Salvar e Aprovar Dados (Nível 1)**.
4. **Candidatura (Nível 2)**: Uma vez aprovado os dados, o botão **🚀 Iniciar Preenchimento Playwright (Nível 2)** ficará ativo. Ao clicar nele, uma janela de navegador física do Chromium se abrirá na sua máquina:
   - Ela navegará até o link da vaga.
   - Fará upload do PDF customizado na página.
   - Preencherá automaticamente os formulários (pretensão, inglês, localidade) com as respostas salvas por você.
   - O robô pausará antes do envio final e deixará a tela disponível para você revisar visualmente e dar o clique de confirmação definitivo de envio!
