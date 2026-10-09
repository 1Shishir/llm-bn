@echo off
REM Gives space freed inside Docker back to Windows by compacting Docker's disk file.
REM Right-click this file > "Run as administrator". Docker is stopped for a few minutes.

net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Please right-click this file and choose "Run as administrator".
    pause
    exit /b 1
)

set VHDX=%LOCALAPPDATA%\Docker\wsl\disk\docker_data.vhdx
if not exist "%VHDX%" (
    echo Docker disk not found at %VHDX%
    pause
    exit /b 1
)

echo Stopping Docker Desktop and WSL...
docker desktop stop
wsl --shutdown
timeout /t 5 /nobreak >nul

for %%A in ("%VHDX%") do echo Size before: %%~zA bytes

echo select vdisk file="%VHDX%"> "%TEMP%\compact-docker.txt"
echo attach vdisk readonly>> "%TEMP%\compact-docker.txt"
echo compact vdisk>> "%TEMP%\compact-docker.txt"
echo detach vdisk>> "%TEMP%\compact-docker.txt"
diskpart /s "%TEMP%\compact-docker.txt"
del "%TEMP%\compact-docker.txt"

for %%A in ("%VHDX%") do echo Size after:  %%~zA bytes

echo Starting Docker Desktop again...
docker desktop start
timeout /t 30 /nobreak >nul
docker start dplan-db
timeout /t 5 /nobreak >nul
docker start dplan-backend dplan-frontend

echo Done.
pause
