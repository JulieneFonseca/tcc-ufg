@echo off
rem Sobe o painel Django em http://127.0.0.1:8000
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Ambiente virtual nao encontrado em .venv
    echo Crie com: py -3.13 -m venv .venv
    echo E instale: .venv\Scripts\python.exe -m pip install -r requirements.txt
    pause
    exit /b 1
)

if not exist ".env" (
    echo Arquivo .env nao encontrado. Copiando de .env.exemplo...
    copy ".env.exemplo" ".env" >nul
)

rem Abre uma pagina local de espera ("Carregando os componentes..."), que entra no painel
rem sozinha assim que o servidor responder
start "" "%~dp0carregando.html"

echo.
echo Carregando os componentes... a primeira inicializacao leva alguns minutos.
echo O navegador abre o painel sozinho quando o servidor estiver pronto.
echo Para parar, feche esta janela ou use Ctrl+C.
echo.
".venv\Scripts\python.exe" manage.py runserver

pause
