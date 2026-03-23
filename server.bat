@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title 💧 Water Billing System (Production)

color 0A
echo ============================================
echo 💧 WATER BILLING MANAGEMENT SYSTEM
echo ============================================
echo    Production Server (Daphne)
echo ============================================
echo.

REM Check Python
python --version >nul 2>&1 || (
    color 0C
    echo ❌ Python not found!
    pause
    exit /b 1
)

REM Check manage.py
if not exist "manage.py" (
    color 0C
    echo ❌ manage.py not found!
    pause
    exit /b 1
)

REM Install/update dependencies (quietly)
echo Installing/updating dependencies...
pip install -r requirements.txt --quiet

REM Fix Pillow if still corrupted (optional but safe)
pip uninstall Pillow -y >nul 2>&1
pip install Pillow --quiet

REM Run migrations
echo Applying database migrations...
python manage.py migrate --noinput
if errorlevel 1 (
    color 0C
    echo ❌ Migrations failed.
    pause
    exit /b 1
)

REM Collect static files
echo Collecting static files...
python manage.py collectstatic --noinput --clear
if errorlevel 1 (
    color 0E
    echo ⚠️  Static files collection had issues, but continuing...
)

REM Create logs folder
if not exist "logs" mkdir logs

REM Limit the number of threads for synchronous DB calls (controls concurrent connections)
set DJANGO_DEFAULT_THREAD_POOL_EXECUTOR_MAX_THREADS=10

REM Start Daphne
echo Starting Daphne on http://0.0.0.0:8000
echo.

daphne -b 0.0.0.0 -p 8000 water_billing_system.asgi:application

if errorlevel 1 (
    color 0C
    echo.
    echo ❌ Server stopped with error.
    pause
)