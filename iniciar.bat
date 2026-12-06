@echo off
rem Lummina: inicia a aplicacao. Se for a primeira vez, instala tudo antes.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [Lummina] Primeira execucao: criando ambiente e instalando dependencias...
    python -m venv .venv || goto :erro
    ".venv\Scripts\python.exe" -m pip install --upgrade pip -q || goto :erro
    rem PyTorch na versao CPU (muito menor que a padrao; este PC nao tem GPU Nvidia)
    ".venv\Scripts\python.exe" -m pip install torch --index-url https://download.pytorch.org/whl/cpu || goto :erro
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :erro
)

rem Desliga a coleta de estatisticas e evita gravar fora da pasta do projeto
set STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
set STREAMLIT_SERVER_HEADLESS=false

echo [Lummina] Abrindo em http://localhost:8501  (Ctrl+C para encerrar)
".venv\Scripts\python.exe" -m streamlit run app.py
goto :eof

:erro
echo [Lummina] Falha na instalacao. Veja a mensagem acima.
pause
