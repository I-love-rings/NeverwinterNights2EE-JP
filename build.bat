@echo off
rem Build version.dll (needs: python -m pip install ziglang)
rem Keep caches and temp files inside the work folder
if not exist "%~dp0work\tmp\zig" mkdir "%~dp0work\tmp\zig"
set "ZIG_GLOBAL_CACHE_DIR=%~dp0work\tmp\zig"
set "ZIG_LOCAL_CACHE_DIR=%~dp0work\tmp\zig"
set "TMP=%~dp0work\tmp\zig"
set "TEMP=%~dp0work\tmp\zig"
cd /d %~dp0src
python ..\tools\gen_proxy.py version
python -m ziglang rc -fo ..\build\version.res version.rc
python -m ziglang cc -target x86_64-windows-gnu -O2 -shared -s -Wall -Wno-unused-function -o ..\build\version.dll nwn2jp.c proxy_version.c version.def ..\build\version.res -lkernel32 -luser32
