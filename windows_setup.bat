@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo [1/5] Installing Python dependencies...
py -m pip install -r requirements.txt || goto :err

echo [2/5] Installing Chromium for Playwright...
py -m playwright install chromium || goto :err

echo [3/5] Logging in to Shimo (browser will open; scan QR then back here press Enter)...
py shimo_login.py || goto :err

echo [4/5] Verifying...
py mcp_client.py shimo_status || goto :err

echo [5/5] Preparing DSH plugin config...
py prepare_bundle.py

echo.
echo DONE. Next: DSH -> Plugins -> Add plugin -> choose the dsh-shimo-mcp folder.
pause
goto :eof

:err
echo.
echo Something failed. Read the message above.
pause
