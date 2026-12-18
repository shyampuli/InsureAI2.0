# Local Setup

## Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python -m app.db.seed
uvicorn app.main:app --reload
```

## Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

Demo: `CUST1001 / Demo@123`.

Configure `SARVAM_API_KEY` in `backend/.env` for multilingual cloud voice and optionally configure NVIDIA for grounded LLM wording.
