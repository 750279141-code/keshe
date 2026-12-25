@echo off
setlocal
rem Build with MSVC Build Tools. Run from the project root.
set "VSDEVCMD="
for /f "usebackq delims=" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSDEVCMD=%%i\Common7\Tools\VsDevCmd.bat"
if not defined VSDEVCMD (
  echo Visual Studio Build Tools not found.
  exit /b 1
)
call "%VSDEVCMD%" -arch=x64 >nul
if errorlevel 1 exit /b 1
if not exist build mkdir build
cl /nologo /std:c11 /W3 /utf-8 /D_CRT_SECURE_NO_WARNINGS /Fe:build\geo-term.exe /Fo:build\ src\*.c ws2_32.lib
if errorlevel 1 exit /b 1
if not exist build\geo-term.exe (
  echo Build failed.
  exit /b 1
)
echo Built build\geo-term.exe
