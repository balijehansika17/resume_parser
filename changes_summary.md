# Resume Parser — Changes Made

## Files Created

### `.env` *(NEW)*
- Moved MongoDB URI, credentials, Ollama URL/model, file paths out of source code
- Prevents accidental credential exposure in Git

### `.gitignore` *(NEW)*
- Ignores `.env`, `uploads/`, `__pycache__/`, `.xlsx` output files
- Stops secrets and generated files from being committed

### `requirements.txt` *(NEW)*
- Lists all 11 dependencies with pinned versions
- Project is now shareable and deployable by anyone

---

## Files Rewritten

### `main.py` — FastAPI Backend
| Issue | Fix Applied |
|---|---|
| Hardcoded MongoDB credentials | Loaded from `.env` via `python-dotenv` |
| No timeout on Ollama API call | Added `timeout=120` to all requests |
| Returns `HTTP 200` on errors | Raises `HTTPException(400/422/500)` properly |
| No retry on LLM parse failure | Added retry loop (2 retries) with fallback |
| Fragile regex JSON extraction | 3-stage parse: direct → strip fences → regex |
| Uploaded files never deleted | `finally` block deletes temp file after processing |
| Excel duplicates on re-upload | Deduplication check by filename before append |
| Debug `print()` statements everywhere | Replaced with `logging` (INFO/WARNING/ERROR) |
| MongoDB connection not validated | Startup connection test with `server_info()` |
| No file type validation | Rejects non-PDF/DOCX with `400 Bad Request` |
| `save_to_excel()` had old commented junk | Rewritten as clean `flatten_list_field()` + `save_to_excel()` |

### `app.py` — Streamlit Frontend
| Issue | Fix Applied |
|---|---|
| ~590 lines of dead commented-out code | Deleted entirely — file is now 284 lines |
| No timeout on backend API call | Added `timeout=180` to `requests.post()` |
| Only CSV download available | Added **Excel download** button alongside CSV |
| Generic error messages | Shows specific error detail from API response |
| `requests.exceptions.Timeout` not caught | Now caught separately with a clear message |
| No failed files summary | Added expandable "Failed Files" section |
| Basic styling | Added Google Fonts (Inter), gradient sidebar, hover effects |

### `pdf_reader.py`
| Issue | Fix Applied |
|---|---|
| Hardcoded Windows path at module level | Removed — now a clean reusable function only |

### `excel_export.py`
| Issue | Fix Applied |
|---|---|
| Hardcoded dummy data test script | Rewritten as proper utility with `export_to_excel()` and `to_excel_bytes()` functions |

---

## Summary Count
- **3 new files** created (`.env`, `.gitignore`, `requirements.txt`)
- **4 existing files** rewritten (`main.py`, `app.py`, `pdf_reader.py`, `excel_export.py`)
- **~700 lines** of dead/commented code removed
- **0 hardcoded secrets** remain in source code
