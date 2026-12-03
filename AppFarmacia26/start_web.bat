@echo off
cd /d "%~dp0"
REM Evita duplicar instancia si el puerto ya está en uso
netstat -ano | findstr ":28182 " | findstr "LISTENING" >nul
if %errorlevel%==0 exit /b 0
start "" "C:\Users\user25\AppData\Local\Python\pythoncore-3.14-64\pythonw.exe" main.py --web --port 28182
