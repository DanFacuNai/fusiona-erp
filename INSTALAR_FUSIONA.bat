@echo off
setlocal EnableExtensions

cd /d "%~dp0"

echo ==================================================
echo FUSIONA ERP - INSTALACION BETA
echo Version 1.1.0-beta.1 - Build 1100
echo ==================================================
echo.

echo [1/5] Verificando Python...
echo.

python --version >nul 2>&1

if errorlevel 1 (
    echo ERROR: No se encontro una instalacion funcional de Python.
    echo.
    echo Instale Python 3.13, 3.14 o 3.15 de 64 bits
    echo y vuelva a ejecutar este instalador.
    echo.
    pause
    exit /b 1
)

python -c "import sys,struct; print(sys.version); sys.exit(0 if (3,13) <= sys.version_info[:2] <= (3,15) and struct.calcsize('P') == 8 else 1)"

if errorlevel 1 (
    echo.
    echo ERROR: Se requiere Python 3.13, 3.14 o 3.15 de 64 bits.
    echo.
    pause
    exit /b 1
)

echo OK

echo.
echo [2/5] Verificando archivos de instalacion...
echo.

if not exist "main.py" goto :files_error
if not exist "requirements-lock.txt" goto :files_error
if not exist "app\" goto :files_error

echo OK
if not exist "fusiona.db" (
    echo.
    echo AVISO: No se encontro fusiona.db.
    echo La Release se distribuye sin base de datos.
    echo Copie la base respaldada de la PC tester a esta carpeta
    echo antes de iniciar FUSIONA.
)

echo.
echo [3/5] Creando entorno virtual...
echo.

if exist ".venv\" (
    echo Se detecto un entorno virtual existente.
    echo Eliminando entorno anterior...

    rmdir /S /Q ".venv"

    if exist ".venv\" (
        echo.
        echo ERROR: No se pudo eliminar el entorno virtual existente.
        pause
        exit /b 1
    )
)

python -m venv .venv

if errorlevel 1 (
    echo.
    echo ERROR: No se pudo crear el entorno virtual.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo.
    echo ERROR: El entorno virtual fue creado incorrectamente.
    pause
    exit /b 1
)

echo OK

echo.
echo [4/5] Actualizando herramientas base...
echo.

".venv\Scripts\python.exe" -m pip install --upgrade pip setuptools wheel

if errorlevel 1 (
    echo.
    echo ERROR: No se pudo actualizar pip.
    pause
    exit /b 1
)

echo OK

echo.
echo [5/5] Instalando dependencias...
echo.

".venv\Scripts\python.exe" -m pip install -r requirements-lock.txt

if errorlevel 1 (
    echo.
    echo ERROR: Fallo la instalacion de dependencias.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m pip check

if errorlevel 1 (
    echo.
    echo ERROR: Se detectaron dependencias incompatibles.
    pause
    exit /b 1
)

echo.
echo Verificando entorno FUSIONA...
echo.

".venv\Scripts\python.exe" -c "import app.application"

if errorlevel 1 (
    echo.
    echo ERROR: FUSIONA no pudo cargar correctamente.
    pause
    exit /b 1
)

echo.
echo ==================================================
echo INSTALACION COMPLETADA CORRECTAMENTE
echo ==================================================
echo.
if not exist "fusiona.db" (
    echo IMPORTANTE: No inicie FUSIONA todavia.
    echo Primero copie la fusiona.db de la PC tester a:
    echo %CD%
    echo.
)
echo Para iniciar FUSIONA cuando la base este en esta carpeta:
echo INICIAR_FUSIONA.bat
echo.
pause
exit /b 0

:files_error
echo.
echo ERROR: La Release esta incompleta.
echo.
pause
exit /b 1