@echo off
REM Setup script for Windows
echo Setting up MCP Servers for Observability Stack...
echo.

REM Check if venv exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate venv
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo Installing dependencies...
pip install --upgrade pip
pip install -r requirements.txt

REM Install MCP server dependencies
echo Installing MCP server dependencies...
cd mcp-servers\docker-mcp
pip install -r requirements.txt
cd ..\prometheus-mcp
pip install -r requirements.txt
cd ..\loki-mcp
pip install -r requirements.txt
cd ..\grafana-mcp
pip install -r requirements.txt
cd ..\devops-automation-mcp
pip install -r requirements.txt
cd ..\..

REM Create .env if it doesn't exist
if not exist ".env" (
    echo Creating .env file from template...
    copy .env.example .env
    echo Please edit .env with your configuration
)

echo.
echo Setup complete!
echo.
echo Next steps:
echo 1. Edit .env with your configuration
echo 2. Start observability stack: cd observability-stack ^&^& docker-compose up -d
echo 3. Configure Cursor with cursor-mcp-config.json
echo 4. Test: python scripts\test_services.py

pause


