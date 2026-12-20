@echo off
setlocal
cd /d "%~dp0"
title Neverwinter Nights 2 EE 日本語化パッチ インストール
echo PC 版「Neverwinter Nights 2: Enhanced Edition」（Steam 版）日本語化パッチをインストールします。
echo.
if not exist "%~dp0game\version.dll" (
  echo version.dll がありません。zip をすべて展開してから実行してください。
  goto :end
)
if not exist "%~dp0game\nwn2jp\nwn2jp.ini" (
  echo game\nwn2jp フォルダがありません。zip をすべて展開してから実行してください。
  goto :end
)
set "GAME="
for /f "tokens=2,*" %%A in ('reg query "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Steam App 2738630" /v InstallLocation 2^>nul ^| find "InstallLocation"') do set "GAME=%%B"
if not defined GAME if exist "%ProgramFiles(x86)%\Steam\steamapps\common\NWN2 Enhanced Edition\nwn2.exe" set "GAME=%ProgramFiles(x86)%\Steam\steamapps\common\NWN2 Enhanced Edition"
if defined GAME if not exist "%GAME%\nwn2.exe" set "GAME="
if not defined GAME (
  echo ゲームのフォルダが見つかりませんでした。
  echo nwn2.exe があるフォルダを、この画面にドラッグ＆ドロップして Enter を押してください。
  set /p "GAME=> "
)
set "GAME=%GAME:"=%"
if not exist "%GAME%\nwn2.exe" (
  echo "%GAME%" に nwn2.exe がありません。中止します。
  goto :end
)
echo ゲームのフォルダ: %GAME%
rem 書き込めないときは管理者として起動し直す
copy /y nul "%GAME%\nwn2jp_write_test.tmp" >nul 2>&1
if errorlevel 1 (
  if "%~1"=="/elevated" (
    echo ゲームのフォルダに書き込めませんでした。中止します。
    goto :end
  )
  echo 管理者の権限が必要です。確認の画面で「はい」を押してください。
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList '/elevated' -Verb RunAs"
  exit /b
)
del "%GAME%\nwn2jp_write_test.tmp" >nul 2>&1
if exist "%GAME%\version.dll" if not exist "%GAME%\nwn2jp\nwn2jp.ini" (
  echo ゲームのフォルダに、ほかのツールの version.dll があります。
  echo 上書きすると、そのツールが動かなくなるので中止します。
  echo （別の日本語化パッチが入っているときは、先にそれを取り除いてください）
  goto :end
)
if exist "%GAME%\ja\NWN2Toolset64.resources.dll" if not exist "%GAME%\nwn2jp\nwn2jp.ini" (
  echo ゲームのフォルダに、ほかのツールセット日本語化（ja フォルダ）があります。
  echo 先にそれを取り除いてから実行してください。中止します。
  goto :end
)
rem 前のバージョンの作業用ファイルは消しておく（訳が変わったときに作り直すため）
if exist "%GAME%\nwn2jp\cache" rmdir /s /q "%GAME%\nwn2jp\cache"
copy /y "%~dp0game\version.dll" "%GAME%\version.dll" >nul || goto :fail
robocopy "%~dp0game\nwn2jp" "%GAME%\nwn2jp" /e /njh /njs /nfl /ndl /np >nul
if errorlevel 8 goto :fail
robocopy "%~dp0game\ja" "%GAME%\ja" /e /njh /njs /nfl /ndl /np >nul
if errorlevel 8 goto :fail
robocopy "%~dp0game\nwn2toolset" "%GAME%\nwn2toolset" /e /njh /njs /nfl /ndl /np >nul
if errorlevel 8 goto :fail
echo.
echo インストールが終わりました。ゲームを起動してください。
echo 英語に戻すときは uninstall.bat を実行してください。
goto :end
:fail
echo.
echo ファイルのコピーに失敗しました。ゲームを終了してから、もう一度実行してください。
:end
echo.
pause
