@echo off
setlocal EnableDelayedExpansion

echo ========================================================
echo   WATER BILLING SYSTEM - MASTER DEPLOYMENT SCRIPT
echo ========================================================
echo.
echo This script will deploy ALL critical fixes to the server.
echo Target Server: 103.181.200.14
echo Target Path:   C:\inetpub\wwwroot\water-billing-management\WBMS_Deployment_Package
echo.

set "SOURCE_ROOT=G:\Pankaj\Embedded systems\wmbms\water_billing_final\wbms"
set "DEST_ROOT=C:\inetpub\wwwroot\water-billing-management\WBMS_Deployment_Package"

:: ---------------------------------------------------------
:: 1. CHECK DESTINATION
:: ---------------------------------------------------------
if not exist "%DEST_ROOT%" (
    echo [ERROR] Destination directory not found!
    echo Checked: "%DEST_ROOT%"
    echo.
    echo Please ensures you are running this on the SERVER machine
    echo or that the mapped drive path is correct.
    pause
    exit /b 1
)

:: ---------------------------------------------------------
:: 2. DEPLOY FILES
:: ---------------------------------------------------------

echo [STEP 1/4] Deploying base.html (Wallet Display Fix)...
copy /Y "%SOURCE_ROOT%\templates\base.html" "%DEST_ROOT%\templates\base.html"
if errorlevel 1 goto :ERROR

echo [STEP 2/4] Deploying api/views.py (Missing Endpoint Fixes)...
copy /Y "%SOURCE_ROOT%\api\views.py" "%DEST_ROOT%\api\views.py"
if errorlevel 1 goto :ERROR

echo [STEP 3/4] Deploying api/urls.py (URL Routing Fixes)...
copy /Y "%SOURCE_ROOT%\api\urls.py" "%DEST_ROOT%\api\urls.py"
if errorlevel 1 goto :ERROR

echo [STEP 4/5] Deploying custom.js (Frontend Logic Fixes)...
copy /Y "%SOURCE_ROOT%\static\js\custom.js" "%DEST_ROOT%\static\js\custom.js"
if errorlevel 1 goto :ERROR

echo [STEP 5/5] Deploying water_billing_system/settings.py (Razorpay Fix)...
copy /Y "%SOURCE_ROOT%\water_billing_system\settings.py" "%DEST_ROOT%\water_billing_system\settings.py"
if errorlevel 1 goto :ERROR

:: ---------------------------------------------------------
:: 3. COLLECT STATIC
:: ---------------------------------------------------------
echo.
echo [STEP 6] Collecting Static Files...
cd /d "%DEST_ROOT%"
python manage.py collectstatic --noinput
if errorlevel 1 (
    echo [WARNING] allowed static collection to fail in case of path issues.
    echo But files were copied.
)

:: ---------------------------------------------------------
:: 4. RESTART HINTS
:: ---------------------------------------------------------
echo.
echo ========================================================
echo   DEPLOYMENT SUCCESSFUL! ✅
echo ========================================================
echo.
echo PLEASE DO THE FOLLOWING NOW:
echo 1. Restart the IIS Server or the Python process.
echo    (If running manually: Ctrl+C and python manage.py runserver 0.0.0.0:8000)
echo.
echo 2. Clear Browser Cache on the WebApp:
echo    - Press Ctrl + Shift + R
echo.
echo 3. Verify:
echo    - Wallet Balance should show ~Rs 743
echo    - 404 Errors for /api/meters/ should disappear
echo.
pause
exit /b 0

:ERROR
echo.
echo [ERROR] File copy failed.
echo Please check permissions or if the file is in use.
pause
exit /b 1
