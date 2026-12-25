@echo off
cd /d "%~dp0"
where python >nul 2>nul || (echo Python bulunamadi. python.org adresinden kurun, sonra tekrar deneyin. & pause & exit /b)
python -c "import PySide6, qrcode, pycaw" 2>nul || python -m pip install PySide6 qrcode pycaw comtypes
start "" pythonw zzzapp.pyw
