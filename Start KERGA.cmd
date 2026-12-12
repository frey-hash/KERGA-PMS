@echo off
setlocal
pushd "%~dp0"
if errorlevel 1 exit /b 1

if exist ".venv\Scripts\python.exe" goto dependencies
echo Creating the KERGA Python environment...
where py >nul 2>&1
if errorlevel 1 goto use_python
py -3 -m venv .venv
if errorlevel 1 goto setup_error
goto dependencies

:use_python
python -m venv .venv
if errorlevel 1 goto setup_error

:dependencies
".venv\Scripts\python.exe" -c "import tkinter, customtkinter, PIL, matplotlib; assert customtkinter.__version__ == '6.0.0'" >nul 2>&1
if not errorlevel 1 goto launch
if exist "wheels\*.whl" goto offline
echo Installing KERGA dependencies. This takes internet access on the first run.
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto setup_error

goto launch

:offline
".venv\Scripts\python.exe" -m pip install --no-index --find-links=wheels -r requirements.txt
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
echo KERGA could not start. The message above gives the error.

:finish_error
pause
popd
exit /b 1
