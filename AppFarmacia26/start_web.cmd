@echo off
cd /d "%~dp0"
REM Evita duplicar instancia si el puerto ya está en uso
netstat -ano | findstr ":28182 " | findstr "LISTENING" >nul
if %errorlevel%==0 exit /b 0
REM pythonw necesita handles de salida válidos; se redirigen a NUL.
start "" /b cmd /c ""C:\Users\user25\AppData\Local\Python\pythoncore-3.14-64\pythonw.exe" main.py --web --port 28182 > NUL 2>&1"
