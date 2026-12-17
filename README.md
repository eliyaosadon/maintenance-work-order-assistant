# Maintenance Work Order Assistant

דיווח תקלה במפעל, תוכנית עבודה מתוך ידע מקומי, ופתיחת פקודת עבודה **רק אחרי אישור מנהל**.

## דרישות מקדימות
Python 3.10+, Git. מפתח Gemini (בלעדיו הזרימה עובדת לפי כללים, והצ'אט לא עובד).

## התקנה והרצה
```bash
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # Mac/Linux: cp
uvicorn app:app --reload        # http://localhost:8000
```

| פקודה | מה עושה |
|---|---|
| `python -m pytest -v` | בדיקות אוטומטיות |
| `python demo.py` | חסימה ללא אישור, מסלול תקין, כשל בכלי |
| `python report.py` | מייצר `docs/as-built.html`, `docs/test-evidence.txt`, `docs/audit-sample.jsonl` |
| `python cli.py submit happy_path` | קלט מקובץ דרך CLI |

מספרי עובד לדוגמה: `DEMO-001` (עובד), `DEMO-003` (מנהל, מאשר).
איפוס ההדגמה: למחוק את `data/state.json`.

## Sample data
`data/sample_requests.json` (קלט), `data/knowledge.json` (Knowledge Base), `data/seed_state.json` (מצב מערכת מדומה).

## ארכיטקטורה
```mermaid
flowchart TD
  UI[Form / JSON / CLI] --> I[1 Intake: validation, duplicate check, idempotency]
  I --> U[2 Understand - LLM]
  U --> R[3 Retrieve: data/knowledge.json]
  R --> P[4 Plan - LLM]
  P <--> T1[Tool: search_history]
  P <--> T2[Tool: check_inventory]
  P --> A{5 Human approval}
  U -. missing info .-> S[Safe stop, no change]
  A -- rejected --> S
  A -- approved --> E[6 Execute: create_work_order, limited retry]
  E --> V[7 Verify and report]
  I & P & A & E & V -.-> DB[(state.json and audit.jsonl)]
  C[AI chat bubble] -. read only .-> SB[(Supabase stock)]
```

## הנחות וכלים
FastAPI, Pydantic, Gemini, pytest, Supabase (קריאת מלאי לצ'אט, לפי `supabase/schema.sql`). נבנה בעזרת Claude.
עובדים ומלאי הם נתוני דוגמה. אין התחברות, ולכן להרצה מקומית בלבד.

## Demo (כמה דקות)
1. באתר: "פתיחת תקלה חדשה", `DEMO-001`, `MCH-201`, "קורא טביעות אצבע לא מזהה", מיקום. מוצגת תוכנית עם מקור `KB-FP`.
2. ניסיון אישור עם `DEMO-001` נחסם. אישור עם `DEMO-003` פותח פקודת עבודה.
3. `python demo.py` מציג חסימה ללא אישור וטיפול בכשל.

## רכיב הקליטה (שלבים 1-3), הרצה עצמאית
```bash
python machine_a.py data/demo/new-request.json --work-orders data/demo/work-orders.json
python machine_a_api.py --work-orders data/demo/work-orders.json --demo --port 8001
```
הפקודה הראשונה מחזירה `ACTIVE_FAULT_DUPLICATE`, כי כבר קיימת פקודה פתוחה. להצלחה: `--work-orders data/demo/empty-work-orders.json`.
בלי `--demo` הרכיב העצמאי משתמש ב-`OPENAI_API_KEY`. בתוך האתר משתמשים ב-Gemini (או OpenAI), ובכשל עוברים למילות מפתח.
קלט: `machine_id` (חובה, `MCH-104`), `description`, ואופציונלית `fault_code`, `request_id`.

[סכמת קלט](contracts/intake.schema.json) · [סכמת המסירה](contracts/machine-a-output.schema.json) · [פלט לדוגמה](data/demo/handoff.json) · [בדיקה מול הדרישות](docs/checklist.md)
