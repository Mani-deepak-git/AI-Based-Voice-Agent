@echo off
REM Windows batch script to run the agentic calendar RAG system

echo ========================================
echo Agentic Calendar RAG System
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.11 or later
    pause
    exit /b 1
)

REM Check if requirements are installed
echo Checking dependencies...
python -c "import sentence_transformers" >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: Failed to install dependencies
        pause
        exit /b 1
    )
)

REM Set environment variables if not already set
if "%OPENAI_API_KEY%"=="" (
    echo WARNING: OPENAI_API_KEY not set. LLM functionality will be limited.
    echo You can set it with: set OPENAI_API_KEY=your_key_here
    echo.
)

REM Set default paths
if "%DOCS_PATH%"=="" (
    set DOCS_PATH=data\docs
)

if "%GOOGLE_CREDENTIALS_PATH%"=="" (
    set GOOGLE_CREDENTIALS_PATH=credentials.json
)

echo Starting application...
echo.

REM Run the application
python app\main.py

pause


