# Maintenance Work Order Assistant

ניתוח תקלה בציוד, היסטוריה ומלאי, תוכנית עבודה, ופתיחת Work Order **רק אחרי אישור אנושי**.
הצ'אטבוט מבוסס על המימוש מ-`Final-Project-backend` (אותו `services/geminiService.js`).

## הרצה
```bash
npm install
cp .env.example .env   # למלא GEMINI_API_KEY
npm start              # http://localhost:3000
npm test               # 5 התרחישים
npm run asbuilt        # docs/as-built.html
```
בלי מפתח Gemini הזרימה עובדת לפי כללים (מילות מפתח); הצ'אט דורש מפתח.

## חלוקה
| אדם | קבצים |
|---|---|
| 1 | `src/intake.js`, `src/store.js` |
| 2 | `src/understand.js`, `src/retrieve.js`, `data/knowledge.json` |
| 3 | `src/plan.js`, `src/tools.js`, `src/schema.js` |
| 4 | `src/approve.js`, `src/errors.js` |
| 5 | `src/audit.js`, `scripts/asbuilt.js`, `test/` |

חיבור: `src/pipeline.js`, `routes/api.js`.

## API
| Method | Path | Body |
|---|---|---|
| POST | `/api/requests` | `{description, equipmentId?}` (אפשר header `Idempotency-Key`) |
| POST | `/api/requests/:id/decision` | `{decision: "approve"\|"reject", approver}` |
| POST | `/api/ai/chat` | `{message, history}` |
| GET | `/api/state`, `/api/audit/:id` | |
