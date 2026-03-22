$ErrorActionPreference = "Stop"

Write-Host "Installing dependencies..." -ForegroundColor Cyan
py -m pip install -r requirements.txt

Write-Host "Starting Streamlit..." -ForegroundColor Cyan
py -m streamlit run app.py

