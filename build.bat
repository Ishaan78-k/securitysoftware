@echo off
cd /d "%~dp0"
python -m pip install -r requirements-lab.txt || goto :fail
call npm install || goto :fail
call npm run build || goto :fail
python -m PyInstaller --noconfirm --onefile --noconsole --distpath lab --name SecureExamAgent agent\agent.py || goto :fail
python -m PyInstaller --noconfirm --onefile --noconsole --distpath lab --name StudyCat agent\cat.py || goto :fail
echo BUILD COMPLETE
pause
exit /b
:fail
echo BUILD FAILED - see the error above
pause
