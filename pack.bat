@echo off

pip uninstall pyopus

echo Cleaning up
rmdir /s /q build
rmdir /s /q dist

echo Building wheel
python setup.py build
python setup.py bdist_wheel

echo Developer install
pip install -e .
