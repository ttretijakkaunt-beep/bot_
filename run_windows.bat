@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
    py -3 -m python_learning_app
) else (
    python -m python_learning_app
)
if errorlevel 1 (
    echo.
    echo Не удалось запустить приложение.
    echo Установи Python 3.10 или новее с сайта python.org и повтори запуск.
    pause
)
