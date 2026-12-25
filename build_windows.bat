@echo off
rem  Zzzapp kurulum programi (Output\Zzzapp-Setup.exe) uretir.
rem  Gerekenler: Python 3.10+  ve  Inno Setup 6 (jrsoftware.org)
rem
rem  KOD IMZALAMA (istege bagli): sertifikan varsa calistirmadan once su iki degiskeni ayarla:
rem      set SIGN_PFX=C:\yol\sertifika.pfx
rem      set SIGN_PASS=sertifika_sifresi
rem  Windows SDK'daki signtool.exe PATH'te olmali. Ayarli degilse imzalama atlanir.
cd /d "%~dp0"
where python >nul 2>nul || (echo Python bulunamadi. & pause & exit /b 1)
python -m pip install --upgrade pyinstaller PySide6 qrcode pycaw comtypes || (pause & exit /b 1)
python -m PyInstaller --noconfirm --clean --noconsole --onedir --name Zzzapp --icon zzzapp.ico ^
  --collect-all pycaw --collect-all comtypes zzzapp.pyw || (pause & exit /b 1)

call :sign "dist\Zzzapp\Zzzapp.exe"

set ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe
if not exist "%ISCC%" set ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe
if not exist "%ISCC%" (
  echo.
  echo Uygulama dist\Zzzapp\ klasorune derlendi ama Inno Setup 6 bulunamadi.
  echo https://jrsoftware.org/isinfo.php adresinden kurup bu dosyayi tekrar calistirin.
  pause & exit /b 1
)
"%ISCC%" installer.iss || (pause & exit /b 1)
call :sign "Output\Zzzapp-Setup.exe"
echo.
echo Hazir: Output\Zzzapp-Setup.exe
pause
exit /b 0

:sign
if "%SIGN_PFX%"=="" (echo [imzalama atlandi: SIGN_PFX ayarli degil] & exit /b 0)
signtool sign /f "%SIGN_PFX%" /p "%SIGN_PASS%" /fd sha256 /tr http://timestamp.digicert.com /td sha256 %1
exit /b 0
