@echo off
rem Record one Telugu request using the bundled Python and Windows client.
rem Start freefall-brain --stt-language te in another terminal first.
"%~dp0..\brain\python\python.exe" -I -B -m freefall.windows_voice --client "%~dp0freefall-windows.exe" %*
