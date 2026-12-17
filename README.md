# Maintenance Work Order Assistant - עוזר AI

מערכת סגורה לפתיחת תקלות במפעל: מסך פתיחה, טופס תקלה (כרגע UI בלבד) ועוזר AI (FastAPI + Gemini + Supabase).

**לפני ההרצה:** להריץ פעם אחת את `supabase/schema.sql` ב-Supabase (SQL Editor), ולהוסיף `SUPABASE_SECRET_KEY` לקובץ `.env`.

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env           # למלא GEMINI_API_KEY
uvicorn app:app --reload       # http://localhost:8000
```

`POST /api/ai/chat` עם `{"message": "...", "history": [{"role": "user", "content": "..."}]}` מחזיר `{"reply": "..."}`.
