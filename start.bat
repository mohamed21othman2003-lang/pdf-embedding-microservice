@echo off
REM PDF Embedding Service - Quick Start Script for Windows
REM This script helps you get the service running quickly on Windows

echo 🚀 PDF Embedding Service - Quick Start
echo ======================================

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python is not installed. Please install Python 3.10 or higher.
    pause
    exit /b 1
)

echo ✅ Python detected

REM Create virtual environment if it doesn't exist
if not exist "venv" (
    echo 📦 Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo 📥 Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

REM Copy environment file if it doesn't exist
if not exist ".env" (
    echo ⚙️  Creating environment configuration...
    copy env.example .env
    echo 📝 Please edit .env file to configure your settings
)

REM Run tests
echo 🧪 Running tests...
python -m pytest tests/ -v

echo.
echo 🎉 Setup complete! You can now start the service:
echo.
echo    # Development mode (with auto-reload):
echo    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
echo.
echo    # Production mode:
echo    uvicorn app.main:app --host 0.0.0.0 --port 8000
echo.
echo    # Using Docker:
echo    docker-compose up --build
echo.
echo 📖 Check README.md for detailed instructions and API examples
echo 🌐 Service will be available at: http://localhost:8000
echo 📚 API documentation: http://localhost:8000/docs
pause
