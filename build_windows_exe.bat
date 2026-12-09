@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    echo Не найден Python Launcher. Установи Python 3.10 или новее.
    pause
    exit /b 1
)
echo Устанавливаю PyInstaller для сборки...
py -3 -m pip install --upgrade pyinstaller
if errorlevel 1 (
    echo Не удалось установить PyInstaller. Проверь подключение к интернету.
    pause
    exit /b 1
)
echo Собираю приложение для Windows...
py -3 -m PyInstaller --noconfirm --clean --onefile --console --name PythonStart learn_python.py
if errorlevel 1 (
    echo Не удалось собрать приложение.
    pause
    exit /b 1
)
echo.
echo Готово: dist\PythonStart.exe
echo Скопируй exe куда удобно. Установленный Python для запуска exe не понадобится.
pause
