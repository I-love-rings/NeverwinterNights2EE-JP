# 配布用の install.bat / uninstall.bat を Shift_JIS（cp932）・CRLF で書き出す。
# zip の中は install.bat・uninstall.bat・README.txt と、ゲームのフォルダにそのまま置く game フォルダ。
import glob, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'package')
# ツールセット用の日本語ファイル（アンインストールではこれだけを消す）
TS = sorted(os.path.relpath(p, os.path.join(ROOT, 'build', 'toolset')) for p in glob.glob(os.path.join(ROOT, 'build', 'toolset', '**', '*.resources.dll'), recursive=True))
if not TS:
    sys.exit('build/toolset にツールセット用の日本語ファイルがない（先に ts_build.ps1）')
DEL_TS = ''.join('if exist "%%GAME%%\\%s" del /f /q "%%GAME%%\\%s"\n' % (t, t) for t in TS)

FIND = r'''set "GAME="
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
'''

ELEVATE = r'''rem 書き込めないときは管理者として起動し直す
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
'''

INSTALL = r'''@echo off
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
''' + FIND + ELEVATE + r'''if exist "%GAME%\version.dll" if not exist "%GAME%\nwn2jp\nwn2jp.ini" (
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
'''

UNINSTALL = r'''@echo off
setlocal
cd /d "%~dp0"
title Neverwinter Nights 2 EE 日本語化パッチ アンインストール
echo PC 版「Neverwinter Nights 2: Enhanced Edition」（Steam 版）日本語化パッチを取り除きます。
echo ゲームのほかのファイルやセーブデータには触れません。
echo.
''' + FIND + r'''if not exist "%GAME%\nwn2jp\nwn2jp.ini" (
  echo このパッチはインストールされていません。
  goto :end
)
''' + ELEVATE + r'''del /f /q "%GAME%\version.dll" || goto :fail
rmdir /s /q "%GAME%\nwn2jp"
if exist "%GAME%\nwn2jp" goto :fail
''' + DEL_TS + r'''rmdir "%GAME%\ja" >nul 2>&1
rmdir "%GAME%\nwn2toolset\Plugins64\ja" >nul 2>&1
echo.
echo 取り除きました。ゲームは英語の表示に戻ります。
goto :end
:fail
echo.
echo 削除に失敗しました。ゲームを終了してから、もう一度実行してください。
:end
echo.
pause
'''


def write(name, text):
    os.makedirs(OUT, exist_ok=True)
    data = text.replace('\r\n', '\n').replace('\n', '\r\n').encode('cp932')
    open(os.path.join(OUT, name), 'wb').write(data)


write('install.bat', INSTALL)
write('uninstall.bat', UNINSTALL)
print('ok', OUT)
