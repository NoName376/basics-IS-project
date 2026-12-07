@echo off
chcp 65001 >nul
title Team 38 - Family Budget Tracker - test run
cd /d "%~dp0"

echo ============================================================
echo  1/4  Unit and acceptance tests of the project (unittest)
echo ============================================================
python -m unittest discover -s tests
if errorlevel 1 echo [unit tests failed]

echo.
echo ============================================================
echo  2/4  End-to-end self check
echo ============================================================
python selfcheck.py
if errorlevel 1 echo [self check failed]

echo.
echo ============================================================
echo  3/4  Acceptance suite, 36 cases (tests\qa)
echo ============================================================
cd tests\qa
python team_suite.py
echo.
echo ============================================================
echo  4/4  Features and languages, 26 cases
echo ============================================================
python team_extra_suite.py

echo.
echo ------------------------------------------------------------
echo  Results are saved in tests\qa\results\*.json
echo ------------------------------------------------------------
pause
