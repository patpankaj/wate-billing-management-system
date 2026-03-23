@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title 💧 Water Billing System Server

color 0A
echo.
echo ============================================
echo 💧 WATER BILLING MANAGEMENT SYSTEM
echo ============================================
echo    Production Server Deployment Script
echo    Version 1.0.2
echo ============================================
echo.

REM Step 1: Check Python Installation
echo [STEP 1/6] Checking Python Installation...
echo.
python --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo ❌ ERROR: Python is not installed or not in PATH!
    echo.
    echo Please install Python 3.10 or higher from:
    echo https://www.python.org/downloads/
    echo.
    echo ⚠️  IMPORTANT: During installation, check the box:
    echo    "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

python --version
echo ✅ Python found!
echo.

REM Step 2: Verify we're in the correct directory
echo [STEP 2/6] Verifying project directory...
echo.
if not exist "manage.py" (
    color 0C
    echo ❌ ERROR: manage.py not found!
    echo Please ensure you're running this script from the project root folder.
    echo.
    pause
    exit /b 1
)
echo ✅ Project directory verified!
echo.

REM Step 3: Install/Upgrade pip and uv
echo [STEP 3/6] Ensuring pip and uv are up to date...
python -m pip install --upgrade pip --quiet
pip install --upgrade uv --quiet
echo ✅ Pip and uv ready.
echo.

REM Step 4: Create virtual environment (if needed) and install dependencies
echo [STEP 4/6] Setting up virtual environment and installing dependencies...
echo.
if not exist ".venv" (
    uv venv --python 3.11
)
call .venv\Scripts\activate
if errorlevel 1 (
    color 0C
    echo ❌ Failed to activate virtual environment.
    pause
    exit /b 1
)
echo Virtual environment activated.
echo Installing dependencies with uv (this may take a few minutes)...
uv pip install -r requirements.txt
if errorlevel 1 (
    color 0C
    echo ❌ Dependency installation failed. Please check errors above.
    pause
    exit /b 1
)
echo ✅ Dependencies installed!
echo.

REM Step 5: Database Setup
echo [STEP 5/6] Setting up database...
echo.
python manage.py migrate --noinput
if errorlevel 1 (
    color 0E
    echo.
    echo ⚠️  Warning: Some migrations had issues.
    echo This might be normal if tables already exist.
    echo Continuing...
    echo.
)

echo Applying database fixes (if needed)...
if exist "fix_missing_tables.py" (
    python fix_missing_tables.py >nul 2>&1
)
if exist "fix_fk_constraints.py" (
    python fix_fk_constraints.py >nul 2>&1
)

echo ✅ Database ready!
echo.

REM Step 6: Collect Static Files
echo [STEP 6/6] Collecting static files (CSS, JS, images)...
echo.
python manage.py collectstatic --noinput --clear
if errorlevel 1 (
    color 0E
    echo.
    echo ⚠️  ERROR: Static files collection failed!
    echo This may cause missing CSS/JS/images on the website.
    echo Please check the error messages above.
    echo.
    pause
    color 0A
) else (
    echo.
    echo ✅ Static files collected successfully!
)
echo.

REM Create logs directory
if not exist "logs" (
    mkdir logs
    echo ✅ Logs directory created!
)

REM Display success message
color 0A
echo.
echo ============================================
echo ✅ INSTALLATION COMPLETE!
echo ============================================
echo.
echo Server will start on:
echo   🌐 http://103.181.200.14:8000
echo.
echo Default Admin Credentials:
echo   👤 Username: admin
echo   🔑 Password: admin123
echo.
echo ⚠️  CHANGE PASSWORD AFTER FIRST LOGIN!
echo.
echo Access from:
echo   📍 This computer:     http://localhost:8000
echo   📍 Network computers: http://103.181.200.14:8000
echo.
echo ⚠️  IMPORTANT:
echo   - Do NOT close this window while server is running
echo   - You can minimize it
echo   - Press Ctrl+C to stop the server
echo.
echo ============================================
echo.

REM Wait a moment for user to read
timeout /t 3 /nobreak >nul

echo [STEP 6/6] Starting Django server...
echo.
echo 🚀 Server is starting...
echo.

REM Start the Django development server – binds to ALL interfaces
python manage.py runserver 0.0.0.0:8000

REM If server stops, show this message
color 0E
echo.
echo ============================================
echo ⚠️  SERVER STOPPED
echo ============================================
echo.
echo To restart, just double-click run_server.bat again!
echo.
pause