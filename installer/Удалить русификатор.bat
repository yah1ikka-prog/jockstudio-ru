@echo off
chcp 65001 >nul
title Удаление русификатора Jock Studio Demo
cd /d "%~dp0"
if not exist "python\python.exe" goto nopython
"python\python.exe" "app\tools\install.py" --remove %*
exit /b %errorlevel%

:nopython
echo.
echo Не найден файл python\python.exe.
echo Сначала распакуйте архив целиком в обычную папку, потом запускайте этот файл.
echo.
pause
exit /b 1
