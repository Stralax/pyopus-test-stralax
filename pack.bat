@echo off

rem Uninstall before building
rem echo Uninstalling PyOPUS. 
rem pip uninstall pyopus

echo Cleaning up
rmdir /s /q build
rmdir /s /q dist

echo Building wheel
python -m build --no-isolation --wheel

rem Developer install via pip3
rem echo
rem echo Performing developer install in current folder. 
rem pip install -e .
