@echo off
setlocal
py -3.12 -B "%~dp0scripts\build.py" %*
exit /b %errorlevel%
