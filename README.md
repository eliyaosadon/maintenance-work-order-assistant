# Maintenance Work Order Assistant - עוזר AI

צ'אט בוט בפייתון (FastAPI + Gemini).

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env           # למלא GEMINI_API_KEY
uvicorn app:app --reload       # http://localhost:8000
```

`POST /api/ai/chat` עם `{"message": "...", "history": [{"role": "user", "content": "..."}]}` מחזיר `{"reply": "..."}`.
