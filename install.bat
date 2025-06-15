@echo off
REM CARTEL Discord Bot Installation Script for Windows
REM This script installs all dependencies and starts both the Discord bot and web server

echo.
echo 🚀 CARTEL Discord Bot Installation Script
echo =========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python not found. Please install Python 3.8 or higher from https://python.org
    pause
    exit /b 1
)

REM Check if Node.js is installed
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Node.js not found. Please install Node.js 18 or higher from https://nodejs.org
    pause
    exit /b 1
)

REM Check if we're in the right directory
if not exist "bot.py" (
    echo ❌ bot.py not found. Please run this script from the project root directory.
    pause
    exit /b 1
)

if not exist "server.js" (
    echo ❌ server.js not found. Please run this script from the project root directory.
    pause
    exit /b 1
)

echo ✅ Python and Node.js found
echo.

REM Install Python dependencies
echo 📦 Installing Python dependencies...
if exist "pyproject.toml" (
    pip install .
) else (
    pip install discord.py psycopg2-binary python-dotenv requests beautifulsoup4 trafilatura aiohttp
)

if %errorlevel% neq 0 (
    echo ❌ Failed to install Python dependencies
    pause
    exit /b 1
)

echo ✅ Python dependencies installed
echo.

REM Install Node.js dependencies
echo 📦 Installing Node.js dependencies...
if exist "package.json" (
    npm install
) else (
    call npm init -y
    npm install express ejs passport passport-discord express-session connect-sqlite3 helmet compression
)

if %errorlevel% neq 0 (
    echo ❌ Failed to install Node.js dependencies
    pause
    exit /b 1
)

echo ✅ Node.js dependencies installed
echo.

REM Check for .env file
if not exist ".env" (
    if exist ".env.example" (
        echo 📋 Creating .env from .env.example...
        copy ".env.example" ".env"
        echo ⚠️  Please configure your .env file with the required values:
        echo    - DISCORD_BOT_TOKEN
        echo    - DISCORD_CLIENT_ID
        echo    - DISCORD_CLIENT_SECRET
        echo    - DATABASE_URL
        echo    - SESSION_SECRET
    ) else (
        echo ⚠️  .env file not found. Please create one with required environment variables.
    )
    echo.
)

REM Create Windows startup script
echo 📝 Creating startup script...
(
echo @echo off
echo.
echo echo 🚀 Starting CARTEL Discord Bot System
echo echo =====================================
echo echo.
echo.
echo REM Check if .env file exists
echo if not exist ".env" ^(
echo     echo ❌ .env file not found. Please create one with required environment variables.
echo     pause
echo     exit /b 1
echo ^)
echo.
echo echo ℹ️  Starting Discord bot...
echo start /b python bot.py
echo timeout /t 2 /nobreak ^>nul
echo.
echo echo ℹ️  Starting web server...
echo start /b node server.js
echo.
echo echo ✅ Both services are running!
echo echo ℹ️  Web dashboard available at: http://localhost:5000
echo echo ℹ️  Press any key to stop all services
echo pause ^>nul
echo.
echo echo 🛑 Shutting down services...
echo taskkill /f /im python.exe ^>nul 2^>^&1
echo taskkill /f /im node.exe ^>nul 2^>^&1
echo echo ✅ Services stopped
) > start.bat

echo ✅ Startup script created: start.bat
echo.

echo ✅ Installation completed successfully!
echo.
echo 🔧 CARTEL Bot Features Installed:
echo - Star Citizen verification system
echo - Real-time status monitoring (30-second intervals)
echo - Discord monetization with SKU management
echo - Web dashboard with live statistics
echo - Multi-guild configuration management
echo - Intelligent status determination with throttling
echo.
echo Next steps:
echo 1. Configure your .env file with the required values:
echo    - DISCORD_BOT_TOKEN (required)
echo    - DISCORD_CLIENT_ID (required)
echo    - DISCORD_CLIENT_SECRET (required)
echo    - DATABASE_URL (required)
echo    - SESSION_SECRET (required)
echo    - STARCITIZEN_API_KEY (optional - for enhanced monitoring)
echo 2. Run 'start.bat' to start both services
echo 3. Access the web dashboard at http://localhost:5000
echo 4. Use /setup command in Discord to configure your server
echo.
echo Key Bot Commands:
echo - /setup              - Initial server configuration
echo - /scstatus           - Enable Star Citizen monitoring
echo - /verify             - User verification system
echo - /generate_license   - Create premium licenses
echo - /botstatus          - Check bot health and statistics
echo.
echo Useful commands:
echo - start.bat           - Start both services
echo - python bot.py       - Start only Discord bot
echo - node server.js      - Start only web server
echo.
pause