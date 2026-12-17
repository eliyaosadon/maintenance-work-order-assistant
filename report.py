"""python report.py: runs the tests and writes the evidence, audit sample and As-Built HTML."""
import html
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parent
DOCS = ROOT / "docs"

tests = subprocess.run([sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
(DOCS / "test-evidence.txt").write_text(tests.stdout + tests.stderr, encoding="utf-8")

tmp = Path(tempfile.mkdtemp())
env = {**os.environ, "STATE_FILE": str(tmp / "s.json"), "AUDIT_FILE": str(tmp / "a.jsonl"),
       "GEMINI_API_KEY": "", "OPENAI_API_KEY": "", "PYTHONIOENCODING": "utf-8"}
demo = subprocess.run([sys.executable, "demo.py"], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")
(DOCS / "audit-sample.jsonl").write_text((tmp / "a.jsonl").read_text(encoding="utf-8"), encoding="utf-8")

rows = lambda data: "".join("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>" for r in data)
svg_file = DOCS / "architecture.svg"
svg = svg_file.read_text(encoding="utf-8") if svg_file.exists() else ""
results = [line.split("::")[1].split()[:2] for line in tests.stdout.splitlines()
           if "::" in line and ("PASSED" in line or "FAILED" in line)]

(DOCS / "as-built.html").write_text(f"""<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8">
<title>As-Built</title><style>body{{font-family:system-ui;max-width:900px;margin:24px auto;padding:0 16px}}
table{{border-collapse:collapse;width:100%}}td{{border:1px solid #ccc;padding:6px}}pre{{direction:ltr;text-align:left;background:#f3f3f3;padding:12px;white-space:pre-wrap}}svg{{max-width:100%;height:auto}}</style>
<h1>As-Built: עוזר פקודות עבודה</h1><p>נוצר: {datetime.now():%d/%m/%Y %H:%M}</p>
<h2>זרימה ורכיבים</h2><table>{rows([
 ("1 Intake", "machine_a.py, intake_sources.py, flow/pipeline.py"), ("2 Understand (LLM)", "understand.py, flow/intake_a.py"),
 ("3 Retrieve", "intake_sources.py, data/knowledge.json"), ("4 Plan (LLM)", "flow/pipeline.py"),
 ("Tools", "flow/tools.py: search_history, check_inventory, create_work_order"),
 ("5 Approve, 6 Execute, 7 Verify", "flow/approve.py"), ("State, Audit", "flow/state.py, flow/audit.py")])}</table>
<h2>תרשים</h2><div dir="ltr">{svg}</div>
<h2>תוצאות בדיקות (מצב כללים, ללא LLM)</h2><table>{rows(results)}</table>
<h2>הדגמה</h2><pre>{html.escape(demo.stdout)}</pre>
<h2>Design vs. As-Built</h2><table>{rows([
 ("LLM", "ללא מפתח או בכשל של Gemini, המערכת עוברת לכללי מילות מפתח. המקור נרשם ב-audit."),
 ("Plan", "ה-LLM מנסח סיכום ובוחר כלי קריאה. צעדים וחלקים נלקחים רק מרשומת הידע."),
 ("Intake / Understand", "נבנו כרכיב נפרד (machine_a) וחוברו דרך מתאם. נוסף ספק Gemini לצד OpenAI."),
 ("State", "קובץ JSON מקומי. Supabase משמש רק לקריאת מלאי בצ'אט."),
 ("אישור", "רק מספר עובד של מנהל.")])}</table>
<h2>מגבלות ידועות</h2><table>{rows([
 ("אין התחברות: מספר העובד מוקלד ידנית. להרצה מקומית בלבד.",),
 ("תקלות אינן נכתבות ל-Supabase, והמלאי שם אינו מסונכרן עם המלאי המקומי.",),
 ("תהליך שרת אחד. ללא מפתח Idempotency, בקשה זהה נחשבת תמיד לאותה בקשה.",),
 ("אין השלמת בקשה קיימת: כשחסר מידע שולחים מחדש.",)])}</table></html>""", encoding="utf-8")
print(tests.stdout[-600:])
sys.exit(tests.returncode or demo.returncode)
