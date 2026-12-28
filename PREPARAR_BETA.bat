@echo off
setlocal EnableExtensions

cd /d "%~dp0"

echo ==================================================
echo FUSIONA ERP - RELEASE PARA PC TESTER
echo Version 1.1.0-beta.1 - Build 1100
echo Paquete sin fusiona.db
echo ==================================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: No se encontro el entorno virtual de desarrollo.
    echo.
    echo Ejecute primero:
    echo INSTALAR_FUSIONA.bat
    echo.
    exit /b 1
)

if not exist "prepare_release.py" (
    echo ERROR: No se encontro prepare_release.py
    exit /b 1
)

".venv\Scripts\python.exe" prepare_release.py

exit /b %ERRORLEVEL%