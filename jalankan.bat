@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
title Qwen3.5-2B-Sisop-Rafa (llamafile)

set "EXE=qwen3.5-2b-sisop-rafa.llamafile.exe"
set "URL=https://github.com/MrEuwn/qwen3.5-2b-sisop-rafa/releases/download/v1.0.0/qwen3.5-2b-sisop-rafa.llamafile.exe"

if exist "%EXE%" goto run

echo ============================================================
echo  Qwen3.5-2B-Sisop-Rafa - unduhan pertama (sekali saja)
echo  Ukuran +/- 1,9 GiB. Butuh internet dan koneksi yang stabil.
echo ============================================================
echo.
where curl.exe >nul 2>nul
if errorlevel 1 goto no_curl
curl.exe -L --fail --retry 3 --retry-all-errors --retry-delay 2 -C - -o "%EXE%" "%URL%"
if errorlevel 1 goto download_fail
echo.
echo Unduhan selesai.
goto run

:no_curl
echo curl.exe tidak ditemukan. Mengunduh lewat PowerShell...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; Invoke-WebRequest -Uri '%URL%' -OutFile '%EXE%'"
if errorlevel 1 goto download_fail
goto run

:download_fail
echo.
echo [GAGAL] Unduhan belum berhasil. Periksa koneksi internet lalu jalankan ulang file ini.
echo Jika ada file %EXE% yang rusak/separuh, hapus dulu lalu coba lagi.
pause
exit /b 1

:run
echo Menjalankan Qwen3.5-2B-Sisop-Rafa...
start "" "%EXE%" %*
exit /b 0
