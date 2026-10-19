# BestInvest — תוכנית שדרוג UI מלאה

> תאריך: 9 במרץ 2026  
> מקור: ניתוח 4 צילומי מסך (בית, ניתוח, סקרינר, הגדרות)

---

## בעיות שזוהו

### 🔴 קריטי — שבור כרגע

| ID | מסך | בעיה |
|----|------|-------|
| X1 | כולם | אין `direction:rtl` גלובלי — כל הטקסט העברי צמוד לשמאל במקום לימין |
| X2 | כולם | כפתור "← נתח" אפור — CSS selector `.stForm button[kind="primary"]` לא תופס את ה-form submit button בגרסת Streamlit הנוכחית |
| H2 | בית | כותרת "מסך עבודה מרכזי" חתוכה — `overflow-x:hidden` על `.block-container` |
| S2 | סקרינר | טאבים "Universe" / "Results" באנגלית |
| S3 | סקרינר | כרטיסים "Build candidate list", "QUICK WATCHLIST" באנגלית |

### 🟠 גבוה — UX שבור

| ID | מסך | בעיה |
|----|------|-------|
| H4 | בית | Shell card title = משפט שלם (30+ מילים) במקום 2-4 מילים |
| H5 | בית | שטח מת 60% מתחת ל-quick picks |
| S4 | סקרינר | כפתורים "Run Screener", "Add AAPL" באנגלית |
| T2 | הגדרות | AI provider dropdown = "openai" raw |
| T3 | הגדרות | Workflow tab labels באנגלית: "Checklist mode", "Graham strict mode" |

### 🟡 ליטוש

| ID | מסך | בעיה |
|----|------|-------|
| H6 | בית + ניתוח | Label "Ticker" באנגלית |
| S5 | סקרינר | "Upload CSV", "Tickers" labels באנגלית |

---

## שלבי ביצוע

### שלב 1 — RTL גלובלי + overflow fix

**קבצים:** `app.py` → `_inject_theme()`

1. הוסף ל-CSS (בתוך `_inject_theme`):
   - `.stApp` ← `direction:rtl; text-align:right;` כשהשפה `he`
   - `.bi-section-header` ← `direction:rtl`
   - `.bi-shell-card` ← `direction:rtl`
   - `.bi-status-line` ← `direction:rtl`
   - `.stTextInput input, .stTextArea textarea` ← `direction:ltr; text-align:left` (ticker symbols LTR)
   - `.stSelectbox` ← `direction:ltr` (dropdown values LTR)
2. שנה `_inject_theme` מ-static Template ל-dynamic RTL/LTR injection
3. הסר `overflow-x:hidden` מ-`.block-container` (חותך טקסט)

### שלב 2 — Form submit button CSS

**קבצים:** `app.py` → `_inject_theme()`

1. הוסף selectors חלופיים:
   - `.stFormSubmitButton button`
   - `[data-testid="stFormSubmitButton"] button`
   - `button[kind="primaryFormSubmit"]`
2. כל ה-selectors הנ"ל מקבלים את אותו gradient styling כמו `.stButton > button[kind="primary"]`

### שלב 3 — Home page fix

**קבצים:** `app.py` → `_render_home_dashboard()`

1. Shell card: `title` ← "התחל ניתוח" (קצר), `body` ← `search_help` (הסבר)
2. הוסף label מתורגם ל-form: `st.text_input(ui['search_placeholder'], ...)` במקום `'Ticker'`

### שלב 4 — Screener full localization

**קבצים:** `app.py` → UI_TEXT dict + `_render_screener_workspace()`

1. הוסף ~16 מפתחות ל-UI_TEXT (he + en):
   - `screener_tab_universe` / `screener_tab_results`
   - `screener_build_title` / `screener_build_body`
   - `screener_watchlist_title` / `screener_watchlist_body`
   - `screener_run` / `screener_add` / `screener_upload` / `screener_tickers_label`
   - `screener_empty_results`
   - `screener_coverage` / `screener_universe_size` / `screener_qualified`
   - `screener_download` / `screener_open_ticker` / `screener_open_selected`
2. החלף כל string hardcoded ב-`_render_screener_workspace()` ל-`ui[key]`

### שלב 5 — Settings localization

**קבצים:** `app.py` → UI_TEXT dict + `_render_settings_tab()`

1. הוסף `format_func` ל-AI provider: `'openai'→'OpenAI'`, `'anthropic'→'Anthropic'`
2. הוסף ל-UI_TEXT: `checklist_mode`, `graham_strict_mode`, `circle_of_competence`
3. החלף strings באנגלית ב-workflow tab

### שלב 6 — Ops tab localization

**קבצים:** `app.py` → UI_TEXT dict + `_render_ops_workspace()`

1. הוסף ל-UI_TEXT: `ops_tab_status`, `ops_tab_quality`, `ops_tab_debug`
2. הוסף: `ops_source`, `ops_confidence`, `ops_degraded`, `ops_fallback_mode`
3. החלף tabs + card titles

### שלב 7 — Analysis workspace labels

**קבצים:** `app.py` → `_render_search_bar()` + `_render_analysis_header()`

1. שנה label 'Ticker' ← `ui['search_placeholder']`
2. שנה 'Company' ← `ui[...]`, 'Quality' ← `ui[...]`, 'Currency' ← `ui[...]`

---

## אימות

- `py_compile app.py` ← exit 0
- `import app; print('ok')` ← ok
- בדיקה ויזואלית: כל הטקסט RTL, כפתור CTA ירוק, סקרינר עברי
