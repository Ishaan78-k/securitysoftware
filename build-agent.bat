@echo off
cd /d "%~dp0"
dotnet publish agent-dotnet -c Release -r win-x64 --self-contained -p:PublishSingleFile=true -p:IncludeNativeLibrariesForSelfExtract=true -o lab || goto :fail
echo BUILD COMPLETE: lab\SecureExamAgentNet.exe
pause
exit /b
:fail
echo BUILD FAILED - see the error above
pause
