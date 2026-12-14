@echo off
setlocal
cd /d "%~dp0.."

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

echo Iniciando Backend Map_Coding en http://127.0.0.1:8765 ...
start "Map_Coding_Api" cmd /k ""%PY_CMD%" -m Api.servidor"

if exist "Ui\package.json" if not exist "Ui\node_modules" (
    echo Instalando dependencias de Ui\ ...
    pushd Ui
    call npm.cmd ci
    popd
)

if exist "Ui\package.json" (
    echo Iniciando Frontend Vite en Ui\ ...
    start "Map_Coding_Ui" cmd /k "cd /d "%~dp0..\Ui" && npm.cmd run dev"
) else (
    echo Aviso: No se encontro Ui\package.json. Solo se inicio el backend.
)

endlocal
