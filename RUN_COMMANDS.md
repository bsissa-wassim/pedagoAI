# PedagoAI run commands

For the project description, architecture, configuration and limitations, see [README.md](README.md).

Use **Windows PowerShell**. These commands describe the original development machine's local Ollama setup with **WSL Ubuntu-24.04**. Run application commands from your repository root so relative MCP paths resolve correctly; replace `D:\PedagoAI` below with your checkout location.

The existing workspace already contains the Python environment, Node dependencies, embedding model and knowledge indexes. Virtual-environment activation is not required.

## 1. Check the local services

```powershell
Set-Location 'D:\PedagoAI'
node --version
.\.venv\Scripts\python.exe --version
wsl.exe --distribution Ubuntu-24.04 --exec ollama list
```

The model configured by `LOCAL_LLM_MODEL` in `.env` must appear in the Ollama model list. The supplied configuration uses `qwen-security:latest`. Do not change the model tag unless that model is installed.

## 2. Start Ollama, if it is not already running

In **terminal A**:

```powershell
wsl.exe --distribution Ubuntu-24.04 --exec ollama serve
```

Keep this terminal open. If Ollama already runs as a service, skip this step. An address-already-in-use message usually means the Ollama server is already listening.

## 3. Start the PedagoAI application

In **terminal B**:

```powershell
Set-Location 'D:\PedagoAI'
.\.venv\Scripts\python.exe -m frontend.server
```

Keep this terminal open. It serves both the API and the frontend; there is no separate frontend build or development server to start. The application starts the Mermaid MCP renderer automatically when a diagram is requested.

## 4. Open and check the application

Open **http://127.0.0.1:8000** in your browser.

Optional API check in **terminal C**:

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/config'
```

This checks the application endpoint. An actual generation also requires the configured model, knowledge indexes and Mermaid renderer to work.

## 5. Run the existing tests

```powershell
Set-Location 'D:\PedagoAI'
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
```

These tests include local retrieval checks and require the existing corpus, embedding model and indexes. They do not require a running application server or perform Ollama lesson generation.

## 6. Run a real generation verification

Keep Ollama and the application running. This command generates a real lesson and diagram. A timestamped output folder keeps verification runs separate.

```powershell
Set-Location 'D:\PedagoAI'
$verificationDirectory = Join-Path 'output/verification' (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
.\.venv\Scripts\python.exe -m tools.verify_mvp --output $verificationDirectory
```

## 7. Rebuild knowledge indexes only after changing the corpus

Stop the application first. These commands update generated indexes, so they are not part of normal startup. They require the configured local embedding model.

```powershell
Set-Location 'D:\PedagoAI'
.\.venv\Scripts\python.exe -m backend.rag.ingestion
```

Only after ingestion reports success, rebuild the corresponding graph:

```powershell
.\.venv\Scripts\python.exe -m backend.rag.knowledge_graph
```

Restart the application afterward.

## 8. Fresh installation only

Skip this section for the current workspace. On a fresh machine, install Python 3.10+, Node.js 20+, WSL with the selected distribution and Ollama before running these commands.

```powershell
Set-Location 'D:\PedagoAI'
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci --prefix integrations/mermaid
if (-not (Test-Path -LiteralPath '.env')) {
    Copy-Item -LiteralPath '.env.example' -Destination '.env'
}
```

Preserve an existing `.env`. Configure its model and transport before startup. Fresh installations also need the local E5 model, prepared knowledge indexes and an installed browser for Mermaid; the dependency installation alone does not provide those artifacts.

## Alternative: native Windows Ollama

Use this alternative only if Ollama and the desired model are installed on Windows rather than in WSL. Start native Ollama if needed:

```powershell
ollama serve
```

In the application terminal, select native loopback HTTP before starting the server:

```powershell
Set-Location 'D:\PedagoAI'
$env:LOCAL_LLM_TRANSPORT = 'http'
$env:LOCAL_LLM_BASE_URL = 'http://127.0.0.1:11434'
.\.venv\Scripts\python.exe -m frontend.server
```

These overrides apply to the current terminal and take precedence over `.env`. The configured model must exist in the native Ollama installation.

## Stop the project

Press **Ctrl+C** in the application terminal. If you started a dedicated foreground Ollama server, press **Ctrl+C** in its terminal too. Do not stop a shared Ollama service merely to close PedagoAI.


## Upload to GitHub

Create an empty GitHub repository, replace the example URL with its URL, and review the staged files before committing:

```powershell
git add .
git diff --cached --stat
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/PedagoAI.git
git push -u origin main
```

Git may request your author name/email if they have not been configured. If Git reports the ownership mismatch caused by the sandbox-created repository, trust this specific checkout from your own terminal:

```powershell
git config --global --add safe.directory D:/PedagoAI
```
