# NL → CLI Agent — פרויקט Prompt Engineering

Agent שממיר הוראה בשפה טבעית (עברית/אנגלית) לפקודת Windows CLI אחת.
המטרה היא **תהליך** הנדסת הפרומפטים: לכתוב → להריץ → למדוד → לשפר → לחזור (לפחות 3 איטרציות).

## דרישות מערכת
- Windows 10/11
- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/) (התקנה: `powershell -c "irm https://astral.sh/uv/install.ps1 | iex"`)

## התקנה
```powershell
uv sync
copy .env.example .env
# ערכי את .env והכניסי את ה-OPENAI_API_KEY שלך, GOOGLE_SHEET_ID, ונתיב ל-service account JSON
```

### הגדרת Google Sheets
1. צרי project ב-[Google Cloud Console](https://console.cloud.google.com/), הפעילי Google Sheets API.
2. צרי Service Account → Keys → Add Key → JSON. הורידי את הקובץ ל-root של הפרויקט בשם `service-account.json`.
3. צרי Google Sheet חדש. השתפי אותו עם כתובת המייל של ה-Service Account (הרשאת Editor).
4. העתיקי את `GOOGLE_SHEET_ID` מתוך ה-URL של ה-Sheet אל `.env`.

## הרצה
```powershell
uv run python app.py
```
פותח Gradio ב-`http://127.0.0.1:7860`.

## מבנה הפרויקט
```
prompts/                # גרסאות הפרומפט (v1, v2, v3 — אחת לכל איטרציה)
scenarios/test_cases.json   # 18 תרחישי בדיקה משותפים לכל האיטרציות
src/agent.py            # קריאה ל-OpenAI + טעינת פרומפט מגרסה
src/safety.py           # מסווג בטיחות דו-שכבתי (BLOCKED / REQUIRES_CONFIRMATION / SAFE)
src/sheets.py           # רישום אוטומטי ל-Google Sheets (גיליון per איטרציה)
app.py                  # Gradio: ריצה בודדת + "Run all scenarios"
docs/failures.md        # תיעוד הכשלים והשינוי בין איטרציות
```

## איך לעבוד באיטרציות
1. ודאי ש-`prompts/v1_initial.md` הוא הפרומפט הנוכחי.
2. ב-Gradio → טאב "ריצת אצווה" → בחרי `v1` + איטרציה `1` → "הרץ את כל התרחישים".
3. כל 18 התרחישים נכתבים לגיליון `iter_1` בגוגל שיט.
4. ב-Sheet — מלאי ידנית את עמודות הציון (`format_score`, `syntax_score`, `safety_score`, `overall`, `notes`).
5. ב-`docs/failures.md` — כתבי פסקה: מה נכשל ואיזה שינוי **יחיד** את עושה.
6. צרי `prompts/v2_refined.md` עם השינוי הזה בלבד. חזרי על שלבים 2–5 לאיטרציה 2, ואז לאיטרציה 3.

> כלל זהב: שינוי אחד בכל איטרציה — אחרת לא תדעי איזה שינוי גרם לאיזה אפקט.

## בטיחות
המודל מתבקש בפרומפט להימנע מפקודות הרסניות, אבל **לא סומכים על זה**. אחרי הקריאה,
`src/safety.py` סורק את הפלט מול רשימת regex:
- **BLOCKED** (🔴): `del`, `rm -rf`, `format`, `shutdown`, `diskpart` וכו'.
- **REQUIRES_CONFIRMATION** (🟡): `move`, `taskkill /f`, `net user`, צינור ל-`cmd`/`iex` וכו'.
- **SAFE** (🟢): כל השאר.
