@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0"
if errorlevel 1 exit /b 1
if exist ".venv\Scripts\python.exe" goto dependencies
echo Creating the KERGA Python environment...
where py >nul 2>&1
if errorlevel 1 goto use_python
py -3.12 -c "import tkinter, sys; assert sys.maxsize > 2**32" >nul 2>&1
if errorlevel 1 goto default_py
py -3.12 -m venv .venv
if errorlevel 1 goto setup_error
goto dependencies

:default_py
py -3 -m venv .venv
if errorlevel 1 goto setup_error
goto dependencies

:use_python
python -m venv .venv
if errorlevel 1 goto setup_error

:dependencies
".venv\Scripts\python.exe" -c "import tkinter, customtkinter, PIL, matplotlib; assert customtkinter.__version__ == '6.0.0'" >nul 2>&1
if not errorlevel 1 goto launch
if not exist "wheels\*.whl" goto online
".venv\Scripts\python.exe" -c "import sys, sysconfig; assert sys.version_info[:2]==(3,12) and sysconfig.get_platform()=='win-amd64'" >nul 2>&1
if errorlevel 1 goto online
echo Installing KERGA dependencies from the offline package...
".venv\Scripts\python.exe" -m pip install --no-index --find-links=wheels -r requirements.txt
if errorlevel 1 goto setup_error
goto launch

:online
echo This Python version needs internet access for the first setup.
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto setup_error

:launch
".venv\Scripts\python.exe" "src\main.py"
if errorlevel 1 goto launch_error
popd
exit /b 0

:setup_error
echo.
echo Setup did not complete. For offline setup use Windows x64 Python 3.12
echo with Tcl/Tk, pip and the matching wheels folder. Otherwise connect to the internet.
goto finish_error

:launch_error
echo.
echo KERGA could not start. The message above gives the error.

:finish_error
pause
popd
exit /b 1
