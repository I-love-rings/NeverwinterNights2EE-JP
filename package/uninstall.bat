@echo off
setlocal
cd /d "%~dp0"
title Neverwinter Nights 2 EE 日本語化パッチ アンインストール
echo PC 版「Neverwinter Nights 2: Enhanced Edition」（Steam 版）日本語化パッチを取り除きます。
echo ゲームのほかのファイルやセーブデータには触れません。
echo.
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
if not exist "%GAME%\nwn2jp\nwn2jp.ini" (
  echo このパッチはインストールされていません。
  goto :end
)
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
del /f /q "%GAME%\version.dll" || goto :fail
rmdir /s /q "%GAME%\nwn2jp"
if exist "%GAME%\nwn2jp" goto :fail
if exist "%GAME%\ja\DotNetMagic200564.resources.dll" del /f /q "%GAME%\ja\DotNetMagic200564.resources.dll"
if exist "%GAME%\ja\GlacialTreeList64.resources.dll" del /f /q "%GAME%\ja\GlacialTreeList64.resources.dll"
if exist "%GAME%\ja\NWN2Toolset64.resources.dll" del /f /q "%GAME%\ja\NWN2Toolset64.resources.dll"
if exist "%GAME%\ja\OEIShared64.resources.dll" del /f /q "%GAME%\ja\OEIShared64.resources.dll"
if exist "%GAME%\ja\QWhale.Common64.resources.dll" del /f /q "%GAME%\ja\QWhale.Common64.resources.dll"
if exist "%GAME%\ja\QWhale.Editor64.resources.dll" del /f /q "%GAME%\ja\QWhale.Editor64.resources.dll"
if exist "%GAME%\ja\QWhale.Syntax64.resources.dll" del /f /q "%GAME%\ja\QWhale.Syntax64.resources.dll"
if exist "%GAME%\ja\Sano.PersonalProjects.ColorPicker.Controls64.resources.dll" del /f /q "%GAME%\ja\Sano.PersonalProjects.ColorPicker.Controls64.resources.dll"
if exist "%GAME%\ja\SourceGrid264.resources.dll" del /f /q "%GAME%\ja\SourceGrid264.resources.dll"
if exist "%GAME%\ja\SourceLibrary64.resources.dll" del /f /q "%GAME%\ja\SourceLibrary64.resources.dll"
if exist "%GAME%\nwn2toolset\Plugins64\ja\AnimationViewer.resources.dll" del /f /q "%GAME%\nwn2toolset\Plugins64\ja\AnimationViewer.resources.dll"
if exist "%GAME%\nwn2toolset\Plugins64\ja\CampaignEditorPlugin.resources.dll" del /f /q "%GAME%\nwn2toolset\Plugins64\ja\CampaignEditorPlugin.resources.dll"
if exist "%GAME%\nwn2toolset\Plugins64\ja\CommunityPlugin.resources.dll" del /f /q "%GAME%\nwn2toolset\Plugins64\ja\CommunityPlugin.resources.dll"
if exist "%GAME%\nwn2toolset\Plugins64\ja\DefaultProcessors.resources.dll" del /f /q "%GAME%\nwn2toolset\Plugins64\ja\DefaultProcessors.resources.dll"
if exist "%GAME%\nwn2toolset\Plugins64\ja\DefaultVerifier.resources.dll" del /f /q "%GAME%\nwn2toolset\Plugins64\ja\DefaultVerifier.resources.dll"
if exist "%GAME%\nwn2toolset\Plugins64\ja\ERFEditorPlugin.resources.dll" del /f /q "%GAME%\nwn2toolset\Plugins64\ja\ERFEditorPlugin.resources.dll"
if exist "%GAME%\nwn2toolset\Plugins64\ja\GFFEditorPlugin.resources.dll" del /f /q "%GAME%\nwn2toolset\Plugins64\ja\GFFEditorPlugin.resources.dll"
if exist "%GAME%\nwn2toolset\Plugins64\ja\ModelViewer.resources.dll" del /f /q "%GAME%\nwn2toolset\Plugins64\ja\ModelViewer.resources.dll"
if exist "%GAME%\nwn2toolset\Plugins64\ja\ModuleConverter.resources.dll" del /f /q "%GAME%\nwn2toolset\Plugins64\ja\ModuleConverter.resources.dll"
if exist "%GAME%\nwn2toolset\Plugins64\ja\ObsidianPlugin.resources.dll" del /f /q "%GAME%\nwn2toolset\Plugins64\ja\ObsidianPlugin.resources.dll"
if exist "%GAME%\nwn2toolset\Plugins64\ja\SoundSetEditorPlugin.resources.dll" del /f /q "%GAME%\nwn2toolset\Plugins64\ja\SoundSetEditorPlugin.resources.dll"
if exist "%GAME%\nwn2toolset\Plugins64\ja\SourceSafePlugin.resources.dll" del /f /q "%GAME%\nwn2toolset\Plugins64\ja\SourceSafePlugin.resources.dll"
if exist "%GAME%\nwn2toolset\Plugins64\ja\UniversalBlueprintChanger.resources.dll" del /f /q "%GAME%\nwn2toolset\Plugins64\ja\UniversalBlueprintChanger.resources.dll"
if exist "%GAME%\nwn2toolset\Plugins64\ja\VFXEditorPlugin.resources.dll" del /f /q "%GAME%\nwn2toolset\Plugins64\ja\VFXEditorPlugin.resources.dll"
if exist "%GAME%\nwn2toolset\Plugins64\ja\WorldMapEditorPlugin.resources.dll" del /f /q "%GAME%\nwn2toolset\Plugins64\ja\WorldMapEditorPlugin.resources.dll"
rmdir "%GAME%\ja" >nul 2>&1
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
