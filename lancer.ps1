$racine = $PSScriptRoot
Start-Process powershell -ArgumentList "-NoExit -Command `"cd '$racine'; uv run uvicorn api:app --port 8000`""
Start-Process powershell -ArgumentList "-NoExit -Command `"cd '$racine\frontend'; npm run dev`""
Start-Sleep -Seconds 8
Start-Process "http://localhost:5173"

#powershell -ExecutionPolicy Bypass -File .\lancer.ps1