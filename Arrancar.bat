@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creando entorno virtual .venv...
    python -m venv .venv
    if errorlevel 1 (
        echo Error al crear .venv. Verifica que Python este instalado en el PATH.
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r Backend\requirements.txt
)

set "PY_CMD=.venv\Scripts\python.exe"
if not exist "%PY_CMD%" set "PY_CMD=python"

echo Iniciando Backend FastAPI en http://localhost:8765 ...
start "Map_Studio_Api" cmd /k ""%PY_CMD%" -m uvicorn Api.servidor:app --host 127.0.0.1 --port 8765 --reload"

if exist "Ui\package.json" (
    echo Iniciando Frontend Vite en Ui\ ...
    start "Map_Studio_Ui" cmd /k "cd /d "%~dp0Ui" && npm run dev"
) else (
    echo Aviso: No se encontro Ui\package.json. Solo se inicio el backend.
)

endlocal
