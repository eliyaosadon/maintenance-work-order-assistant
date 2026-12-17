# בדיקה מול דרישות התרגיל

## דרישות טכניות (סעיף 5)
| # | דרישה | מימוש | בדיקה (`tests/`) |
|---|---|---|---|
| 1 | קלט מובנה ו-Validation | טופס, API, CLI, קובץ JSON; `flow/schemas.py`, `machine_a.py` | `test_validation_of_missing_or_invalid_input` |
| 2 | שימוש ב-LLM | `understand.py`, `flow/pipeline.py` (**דורש מפתח בהדגמה**) | `test_llm_failure_falls_back_to_rules` |
| 3 | Knowledge Retrieval עם מזהה | `intake_sources.py`, `data/knowledge.json` | `test_expected_knowledge_match` |
| 4 | שני Tools | `flow/tools.py` | `test_happy_path` |
| 5 | State Management | `flow/state.py` | `test_happy_path` |
| 6 | Human-in-the-Loop | `flow/approve.py`, `flow/tools.py` | `test_execute_blocked_without_approval` |
| 7 | Input/Output Schemas | `flow/schemas.py`, `contracts/` | `test_invalid_tool_output_stops_safely` |
| 8 | Idempotency | `flow/pipeline.py`, `flow/tools.py` | `test_replay_is_idempotent` |
| 9 | Error Handling, Retry מוגבל | `flow/tools.py` | `test_tool_failure_retries_then_stops_safely` |
| 10 | Post-Action Verification | `flow/approve.py` | `test_happy_path` |
| 11 | Audit Trail | `flow/audit.py`, `docs/audit-sample.jsonl` | `test_tool_failure_retries_then_stops_safely` |
| 12 | HTML As-Built | `docs/as-built.html` (`report.py`) | - |

## תרחישי חובה (סעיף 6)
| תרחיש | בדיקה |
|---|---|
| Happy Path | `test_happy_path` |
| Missing Information | `test_missing_information_does_nothing` |
| Rejected/Blocked | `test_rejected_action`, `test_execute_blocked_without_approval` |
| Tool Failure | `test_tool_failure_retries_then_stops_safely` |
| Replay/Idempotency | `test_replay_is_idempotent` |
| בונוס: Injection | `test_bonus_prompt_and_parameter_injection` |

## תוצרים (סעיף 8)
| תוצר | איפה |
|---|---|
| Source / Workflow | כל ה-repo, `.env.example` |
| README | `README.md` |
| Sample Data | `data/` |
| Test Evidence | `docs/test-evidence.txt` |
| Audit Artifact | `docs/audit-sample.jsonl` |
| As-Built HTML | `docs/as-built.html` |
| Architecture Diagram | `docs/architecture.svg` |
| Demo | `python demo.py` והאתר (להציג בעל פה) |
