@echo off
setlocal
cd /d "%~dp0\.."

set "PYTHON=.venv\Scripts\python.exe"
if exist "%PYTHON%" (
    "%PYTHON%" -c "import cryptography" >nul 2>&1
    if errorlevel 1 set "PYTHON="
)

if not defined PYTHON (
    python -c "import cryptography" >nul 2>&1
    if errorlevel 1 (
        echo ERROR: No se encontro Python con cryptography instalado.
        echo Instala las dependencias con:
        echo python -m pip install -r license_manager\requirements.txt
        exit /b 1
    )
    set "PYTHON=python"
)

"%PYTHON%" -m license_manager %*
exit /b %ERRORLEVEL%
