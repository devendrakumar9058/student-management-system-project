@echo off
setlocal

echo Installing dependencies...
py -m pip install -r requirements.txt
if errorlevel 1 exit /b 1

echo Starting Streamlit...
py -m streamlit run app.py

