READ ME — PUT YOUR APP ONLINE (NO EDITS)

WHERE TO PASTE (IMPORTANT)
1) Open this folder.
2) Copy EVERYTHING inside into: C:\LiverSWEApp
3) If asked, click "Replace files in the destination". Done.

WHAT THIS CONTAINS
- backend/main.py + requirements.txt + liver_fibrosis_model.pkl (API + your model)
- frontend/src/* + index.html + package.json + vite.config.js + .env.production
- Dockerfile + .dockerignore
- render.yaml (optional)

DEPLOY
1) Push to GitHub (Git Bash):
   cd /c/LiverSWEApp
   git init && git add . && git commit -m "Deploy pack with model"
   git branch -M main
   git remote add origin https://github.com/<your-user>/<your-repo>.git
   git push -u origin main

2) Render:
   - New + → Web Service → pick your repo
   - Environment: Docker
   - Health Check Path: /health
   - Create → Open the public URL (UI /, API /predict, Health /health)

OPTIONAL API KEY
- In Render → Environment → add: API_KEY = super-secret
- Frontend will send X-API-Key if VITE_API_KEY is set in frontend/.env.production
