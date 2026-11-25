@echo off
rem Builds the PyOPUS wheel into dist\ .
rem Run in the Python (virtual) environment PyOPUS is built for. Requires
rem meson, meson-python, ninja, numpy, build, and wheel, and MinGW-w64
rem (WinLibs, UCRT runtime) with gcc, g++, and gfortran on the PATH.
rem buildtools\mingw.ini makes Meson use MinGW instead of Microsoft Visual C++.
rem The wheel is built from the source tree including uncommitted changes.

where gfortran >nul 2>nul
if errorlevel 1 (
	echo gfortran not found. Add the bin folder of MinGW-w64 ^(WinLibs^) to PATH.
	exit /b 1
)

set NATIVEARGS=-Csetup-args=--native-file=%~dp0buildtools\mingw.ini

echo Cleaning up
if exist dist rmdir /s /q dist
for /d %%d in (.mesonpy-*) do rmdir /s /q "%%d"

python -c "import sysconfig, sys; sys.exit(1 if sysconfig.get_config_var('Py_GIL_DISABLED') else 0)"
if errorlevel 1 (
	rem No limited API ^(abi3^) on free-threaded Python
	set BUILDARGS=-Csetup-args=-Dpython.allow_limited_api=false
	set FREETHREADED=1
) else (
	set BUILDARGS=
	set FREETHREADED=0
)

echo Building wheel
python -m build --no-isolation --wheel %NATIVEARGS% %BUILDARGS%
if errorlevel 1 exit /b 1

if "%FREETHREADED%"=="0" (
	rem meson-python tags abi3 wheels with the building interpreter's version.
	rem The extensions use the Python 3.10 limited API.
	echo Setting wheel Python tag to cp310
	for %%w in (dist\*-abi3-*.whl) do python -m wheel tags --remove --python-tag cp310 "%%w"
)

rem Editable ^(developer^) install
rem python -m pip install --no-build-isolation --no-deps %NATIVEARGS% %BUILDARGS% -e .
