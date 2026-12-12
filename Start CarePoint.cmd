@echo off
setlocal
pushd "%~dp0"
if errorlevel 1 exit /b 1

if exist ".venv\Scripts\python.exe" goto dependencies
echo Creating the CarePoint Python environment...
where py >nul 2>&1
if errorlevel 1 goto use_python
py -3 -m venv .venv
if errorlevel 1 goto setup_error
goto dependencies

:use_python
python -m venv .venv
if errorlevel 1 goto setup_error

:dependencies
".venv\Scripts\python.exe" -c "import customtkinter" >nul 2>&1
if not errorlevel 1 goto launch
echo Installing CarePoint dependencies. This takes internet access on the first run.
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto setup_error

:launch
".venv\Scripts\python.exe" main.py
if errorlevel 1 goto launch_error
popd
exit /b 0

:setup_error
echo.
echo Setup did not complete. Install Python 3.11 or newer with Tcl/Tk, check your
echo internet connection, and try again. See README.md for manual setup.
goto finish_error

:launch_error
echo.
echo CarePoint could not start. The message above gives the error.

:finish_error
pause
popd
exit /b 1
