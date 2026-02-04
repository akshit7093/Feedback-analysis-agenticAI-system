@echo off
REM Quick Start Script for Feedback Analysis System (Windows)
REM ==========================================================

echo ==============================================
echo Feedback Analysis System - Quick Start
echo ==============================================
echo.

REM Check Python version
echo Checking Python version...
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    exit /b 1
)

for /f "tokens=2" %%a in ('python --version') do set PYTHON_VERSION=%%a
echo Found Python %PYTHON_VERSION%
echo.

REM Check if virtual environment exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
    echo Virtual environment created
) else (
    echo Virtual environment already exists
)
echo.

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
echo Virtual environment activated
echo.

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip >nul 2>&1
echo Pip upgraded
echo.

REM Install requirements
echo Installing dependencies...
pip install -r requirements.txt >nul 2>&1
echo Dependencies installed
echo.

REM Create directories
echo Creating directories...
if not exist "data\output" mkdir data\output
if not exist "data\logs" mkdir data\logs
echo Directories created
echo.

REM Check for .env file
if not exist ".env" (
    echo Creating .env file from template...
    copy .env.example .env >nul
    echo Please edit .env file with your API keys
) else (
    echo .env file exists
)
echo.

REM Test provider
echo Testing LLM provider...
python src/main.py test-provider
echo.

echo ==============================================
echo Setup complete!
echo ==============================================
echo.
echo Next steps:
echo.
echo 1. Edit .env file with your API keys (if using cloud providers)
echo.
echo 2. Run the demo:
echo    make demo
echo.
echo 3. Or launch the UI:
echo    make ui
echo.
echo 4. Or use Docker:
echo    docker-compose up -d
echo.
echo For more options, see README.md
echo.

pause
