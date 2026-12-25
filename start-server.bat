@echo off
cd /d "%~dp0"
if not exist secret.txt python -c "import secrets; open('secret.txt','w').write(secrets.token_hex(32))"
set /p JWT_SECRET=<secret.txt
echo Students open http://THIS-PC-IP:8000  (IPv4 address below)
ipconfig | findstr IPv4
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
pause
