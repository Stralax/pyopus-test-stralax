@echo off

rem Uninstall before building
rem echo Uninstalling PyOpus. 
rem pip uninstall pyopus

echo Cleaning up
rmdir /s /q build
rmdir /s /q dist

echo Building wheel
python setup.py build
python setup.py bdist_wheel

rem Developer install via pip3
rem echo
rem echo Performing developer install in current folder. 
rem pip install -e .
