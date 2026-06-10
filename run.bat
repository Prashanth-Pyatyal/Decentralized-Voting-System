@echo off
echo ============================================
echo  E-Voting System - Ethereum Blockchain
echo ============================================
echo.
echo 1. Start Ganache on port 7545 BEFORE starting this server
echo    (each server start resets all votes to 0)
echo 2. Admin login: admin / admin
echo 3. App URL: http://127.0.0.1:8000/
echo.
python manage.py runserver
pause
