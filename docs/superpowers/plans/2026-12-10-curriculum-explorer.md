# Curriculum and Syllabi Explorer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:**
- Replace the plain Curricula and Syllabi hub with a Bento-style explorer.
- Turn the "Loading…" programme and syllabus pages into the same explorer: 89 real programme pages and one shared syllabus page.
- Keep strictly to DBIM v3 and GIGW 3.0.

**Architecture:**
- **Generator:** a Python generator in `tools/curriculum/` reads the saved official data (`nitrkl/_q/academic-curriculum/*.json`, `nitrkl/_q/syllabus/b*.json`, and the hub page). It writes clean JSON to `nitrkl/_q/curriculum/` and static HTML pages into `nitrkl/Academic/`.
- **Page frame:** each page is wrapped in the site's existing shell (header, side menu, footer), taken from the base commit `da7550bb`, the same way the earlier sections were built.
- **Front-end:** one stylesheet and one script (`curriculum.css`, `curriculum.js`) add the hub search, the semester picker and the syllabus renderer.

**Tech Stack:** Python 3 (standard library only, `unittest`), static HTML, CSS, vanilla JS, headless Chrome checks (Node, existing scratchpad tools).

**Spec:** `docs/superpowers/specs/2026-12-10-curriculum-explorer-design.md`

## Global Constraints

- **Colours:** only #771D1D, #A72626, #D75151, #FAAAAA, #FCDADA, plus #FFFFFF, #EBEAEA, #150202, #C6C6C6, #8E8E8E and #606060.
  - Gradients only between two Cinnamon shades.
  - White text only on #771D1D or #A72626. No text on #D75151.
- **Type:**
  - Noto Sans.
  - Desktop sizes H1 36, H2 24, H3 20, body 16 and 14, small 12 px.
  - At ≤ 640 px: 24, 20, 16, 14 and 12, 10 px.
  - Line height 1.2–1.5, body left-aligned.
- **Tables:**
  - Every list is a real `<table>` with a `<caption>` and `th scope`.
  - Text cells left, number cells right, `th` centred.
- **Buttons:**
  - At most 3 words.
  - One padding (10px 18px).
  - Distinct `:hover`, `:focus-visible` and `[disabled]` styles.
- **Icons:** existing line SVG icons from `assets/site/icons/`, in #771D1D or white, at 24 px.
- **Contrast:** 4.5:1 for text, 3:1 for ring arcs and control edges. Theory/lab never shown by colour alone.
- **Layout:**
  - No horizontal scroll at 320 px.
  - No auto-moving content.
  - Hover/focus changes only, removed under `prefers-reduced-motion`.
- **Every page:**
  - `Last reviewed <time datetime="2026-12-10">10 Dec 2026</time>`.
  - `<title>`, `lang` and meta description.
  - Breadcrumb from Home.
  - Prints on A4.
- **Content:** official text kept exactly. No merging or de-duplication. Nothing invented: a part with no data is left out.
- **Git:**
  - Branch `redesign/students`, local commits only, no push.
  - Never commit `*.mp4`, `dbim.pdf` or `gigw.pdf`.
  - Media paths must match `git ls-files` case exactly.

## Review Focus

1. **The 18 programmes with no semester plan** (ids 163–170, 172, 184–188, 194, 196–198): the page shows their course lists with no ring section and no credit tile. It must not show an empty "Semesters" area or a "0 credits" tile.
2. **Search links without a programme** (`/Academic/Syllabus/?sid=5682`, as stored in `search.json`): the page uses the course's first appearance for context and shows the syllabus. It never shows "not found".
3. **Syllabi whose module text doesn't split into "Module N (X hours)"**: the official text shows as one block under "Syllabus". Hours and bars are left out, and nothing is dropped.
4. **Course search typed as digits or with stray spacing** ("1003", "ma 1003", "Thermo dynamics"): it still finds MA1003 and thermodynamics courses. With no match, it offers the closest programmes instead of a blank.
5. **Old links** `/Academic/Curriculum/?id=1&amp;x` (the `&amp;` damage seen in the site's own links): these still forward to the right programme page.

---

## File map

- `tools/curriculum/parse.py`: reads the saved official data into Python dicts. Pure and tested.
- `tools/curriculum/emit.py`: writes `nitrkl/_q/curriculum/*.json` and updates `nitrkl/_q/search.json`.
- `tools/curriculum/pages.py`: builds the HTML (hub, 89 programme pages, the forwarder and the syllabus shell) inside the site shell.
- `tools/curriculum/shell.py`: `wrap()`, ported from the scratchpad `fs/pack.py` `build()`, so the repo owns it.
- `tools/curriculum/build.py`: entry point. Runs parse, emit, then pages.
- `tools/curriculum/test_parse.py`, `test_pages.py`: unit tests.
- `nitrkl/assets/site/curriculum.css`, `curriculum.js`: front-end.
- Scratchpad `tour/cx_tests.mjs`: headless Chrome checks. They are not committed, which matches the earlier sections.

---

### Task 1: Parse programmes and syllabi

**Files:**
- Create: `tools/curriculum/parse.py`, `tools/curriculum/test_parse.py`

**Interfaces:**
- Produces:
  - `load_programmes(site: str) -> list[dict]`. Each dict:
    - `{id:int, file:str, name:str, level:str, years:int, dept_code:str, dept:str, slug:str,`
    - `semesters:[{n:int, courses:[Course]}], lists:[{title:str, courses:[Course]}], outcomes:[{title:str, rows:[[str,str]]}]}`
  - `Course = {code:str, name:str, ltp:str, credits:str, sid:int, lab:bool}`. `credits` is kept as the given string.
  - `parse_syllabus(sid:int, rec:{t,b}) -> {sid, code, name, ltp, credits, nature, modules:[{n:int, hours:int|None, title:str, text:str}], raw_syllabus:str|None, objectives:[str], outcomes:[str], essential:[str], supplementary:[str]}`
  - `load_syllabi(site) -> dict[int, dict]`

- [ ] **Step 1: Write failing tests** (`test_parse.py`, `unittest`, reading the real repo data):

```python
P = {p["id"]: p for p in load_programmes(SITE)}
def test_count(): assert len(P) == 89
def test_biomedical():
    p = P[1]
    assert (p["name"], p["level"], p["years"], p["dept_code"]) == ("Biomedical Engineering", "B.Tech.", 4, "BM")
    assert p["slug"] == "biomedical-engineering-btech"
    assert [len(s["courses"]) for s in p["semesters"]] == [8, 8, 7, 8, 4, 5, 3, 1]
    assert sum(float(c["credits"]) for s in p["semesters"] for c in s["courses"]) == 98
    c = p["semesters"][0]["courses"][0]
    assert c == {"code": "EC1000", "name": "Basic Electronics Engineering", "ltp": "3-0-0", "credits": "3", "sid": 5682, "lab": False}
    assert sum(c["lab"] for s in p["semesters"] for c in s["courses"]) == 19
def test_no_semester_programmes():
    assert sorted(i for i, p in P.items() if not p["semesters"]) == [163,164,165,166,167,168,169,170,172,184,185,186,187,188,194,196,197,198]
def test_slugs_unique(): assert len({p["slug"] for p in P.values()}) == 89
def test_part_time_slug(): assert P[164]["slug"] == "geotechnical-engineering-mtech-part-time"
def test_lists_kept(): assert any(l["title"] == "List of Elective Courses" for l in P[1]["lists"])
def test_ma1003():
    s = parse_syllabus(8243, SYL[8243])
    assert (s["code"], s["name"], s["ltp"], s["credits"], s["nature"]) == ("MA1003", "Mathematics - I", "3-0-0", "3", "Theory")
    assert [(m["n"], m["hours"], m["title"]) for m in s["modules"]] == [(1,16,"Differential Calculus"),(2,10,"Integral Calculus"),(3,10,"Vector Calculus")]
    assert "Rolle’s Theorem" in s["modules"][0]["text"]
    assert len(s["outcomes"]) == 5 and s["outcomes"][0].startswith("CO1:")
    assert len(s["objectives"]) == 4
def test_all_syllabi_parse(): assert len(SYL) == 3644 and all(parse_syllabus(k, v)["code"] for k, v in SYL.items())
def test_unsplittable_module_text_kept():
    rec = {"t": "XX1000: Test", "b": '<p><b>Subject {L-T-P / C} :</b> XX1000 : Test { 3-0-0 / 3}</p><h2 id="syllabus">Syllabus</h2><table><tr><td>Module 1 :</td><td><p>Plain text without hours</p></td></tr></table>'}
    s = parse_syllabus(1, rec)
    assert s["modules"] == [] and s["raw_syllabus"] == "Plain text without hours"
```

- [ ] **Step 2: Run** `python -m unittest tools/curriculum/test_parse.py`. Expected: FAIL (ImportError).

- [ ] **Step 3: Implement `parse.py`**

  **Programme parsing:**
  - **Title, level and years:** from the `<h2>`, `Name (Level - Nyrs)`. Level strings are as listed in the spec survey, for example `Part-Time M.Tech.`.
  - **Department:** from the hub's `<summary>CODE : Name</summary>` groups, matched by the `?id=N` links inside each group.
  - **Semesters:** `<summary>(\d+)\w\w Semester`.
  - **Lists:** "List of Elective Courses", "List of Minor Degree Courses", "List of Elective Courses Offered by Other Departments".
  - **Outcomes:** every other summary, for example POs, PEOs, PSOs and "Knowledge and Attitude Profile (WK)". Keep `<b>` and turn the other tags into text.
  - **Course rows:** each row is code, name, L-T-P, credit and `sid=` from the link.
  - **Lab rule:** `lab = L == "0" and P != "0"`.
  - **Slug:** lower-case name plus a level key, where the level key is:
    - `btech`, `mtech`, `mtech-part-time` or `msc`;
    - `dual-degree` or `integrated-msc`;
    - `barch`, `ma`, `murp`, `mba` or `executive-mba`.
    - Non-alphanumerics in the name become `-`.

  **Syllabus parsing:**
  - **Header:** from `Subject {L-T-P / C} : CODE : Name { l-t-p / c}`; nature from `Subject Nature :`.
  - **Modules:** split the Syllabus section text on `Module\s*(\d+)\s*\(\s*(\d+)\s*(?:hours?|hrs?)\s*\)`. The title is the text before the first `:` when it is under 60 characters.
  - **No match:** set `modules = []` and put the whole syllabus text in `raw_syllabus`.
  - **Objectives, outcomes and reading:** objectives and outcomes are the rows of their sections. Outcomes are also split on `<br/>`. Essential and supplementary reading are the rows of their sections.

- [ ] **Step 4: Run tests.** Expected: PASS (10 tests).
- [ ] **Step 5: Commit** `tools/curriculum/parse.py`, `test_parse.py` with the message "Curriculum: parse programmes and syllabi".

### Task 2: Emit data files and search entries

**Files:**
- Create: `tools/curriculum/emit.py`; add tests to `test_parse.py`
- Writes:
  - `nitrkl/_q/curriculum/programmes.json`
  - `nitrkl/_q/curriculum/p/<id>.json`
  - `nitrkl/_q/curriculum/courses.json`
  - `nitrkl/_q/curriculum/syl/b<sid % 256>.json`
- Modifies: `nitrkl/_q/search.json`

**Interfaces:**
- Consumes: Task 1 functions.
- Produces (read by `curriculum.js`):
  - `programmes.json`: `[[id, slug, name, level, years, dept_code], …]`
  - `p/<id>.json`: `{id, slug, name, level, sems: [[n, [[sid, code, name], …]], …]}`
  - `courses.json`: `{"p": {id: [name, level, slug]}, "c": [[sid, code, name, ltp, credits, [[id, sem_or_0], …]], …]}`, with one entry per sid. `sem_or_0` is 0 when the course is only in a list.
  - `syl/b<k>.json`: `{sid: <parse_syllabus dict> + "in": [[id, sem_or_0], …]}`
- `emit_all(site) -> dict` returns counts `{programmes, courses, syllabi, search_updated}`.

- [ ] **Step 1: Failing tests**
  - `emit_all` on a temporary copy of `_q`: `programmes == 89` and `syllabi == 3644`.
  - Every sid in any programme table appears in `courses.json`.
  - `courses["c"]` row for 8243 has 26 distinct programme ids.
  - After the update, `search.json` keeps exactly 10,067 entries.
  - The entry that had `u == "/Academic/Curriculum/?id=1"` now has `u == "/Academic/Curriculum/biomedical-engineering-btech/"` and `t == "Biomedical Engineering, B.Tech."`, with `x` unchanged.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement `emit_all(site: str) -> dict`.** Write JSON with `ensure_ascii=False` and `separators=(",", ":")`. Rewrite only the 89 "Curriculum" search entries.
- [ ] **Step 4: Run.** Expected: PASS. Also check that the `nitrkl/_q/curriculum/` total size is printed and under 20 MB.
- [ ] **Step 5: Commit** the tool, its tests and the generated `nitrkl/_q/curriculum/` + `search.json`, with the message "Curriculum: data files".

### Task 3: Shell and HTML pages

**Files:**
- Create: `tools/curriculum/shell.py`, `tools/curriculum/pages.py`, `tools/curriculum/build.py`, `tools/curriculum/test_pages.py`
- Writes:
  - `nitrkl/Academic/CurriculaSyllabi/index.html`
  - `nitrkl/Academic/Curriculum/index.html` (forwarder)
  - `nitrkl/Academic/Curriculum/<slug>/index.html` × 89
  - `nitrkl/Academic/Syllabus/index.html`
- Modifies: `tools/redesigned.txt` (append the 92 paths, sorted, no duplicates)

**Interfaces:**
- `wrap(rel, base, title, desc, lede, body, crumb_html) -> str` in `shell.py`:
  - Takes the page from `git show da7550bb:nitrkl<base>index.html` and adds `curriculum.css` and `curriculum.js`. It does not add inner-sections, publications or staff.
  - Removes `data-viewer` and replaces the `<title>`, meta description, `h1`, lede, crumb and Last reviewed.
  - Puts `body` inside `#ipBody`.
  - `base` is `/Academic/CurriculaSyllabi/` for the hub and the programme pages, `/Academic/Curriculum/` for the forwarder and `/Academic/Syllabus/` for the syllabus page.
- `programme_html(p) -> str`, `hub_html(programmes) -> str`, `forwarder_html(programmes) -> str`, `syllabus_shell_html() -> str` in `pages.py`.

**Markup contract** (class names used by Task 4):
- **Bento band:**
  - `<section class="cx-band">` with `.cx-main` (gradient tile: eyebrow, `h2.cx-name`, `.cx-acts` buttons).
  - Four `.cx-num` tiles, each with `.cx-num-n` and `.cx-num-l` and a modifier: `--k` (#771D1D), `--2` (#A72626), `--w` (white with Linen outline) or `--p` (#FCDADA).
- **Programme number tiles:**
  - With semesters: Semesters, "Credits in the plan" (the sum), Courses (all semester rows), Laboratories.
  - Without semesters: "Course lists" (count of lists), Courses (rows across lists), Laboratories, and Years (from the title).
- **Semester picker:**
  - `<nav class="cx-sems" aria-label="Semesters">` with one `<h3 class="cx-yr">Year N</h3>` per 2 semesters.
  - Each semester is `<a class="cx-sem" href="#sem-N" data-sem="N">` with an inline SVG ring (`aria-hidden`) and text "Semester N" / "X theory, Y labs".
  - The ring is r=15 and stroke 5. The #771D1D arc is the theory credit share and the #D75151 arc the lab share, with a 2-unit white gap at each join.
- **Semester tables:** `<section class="cx-semtab" id="sem-N">` each holds `<table class="cx-t">`.
  - Caption: "Semester N courses".
  - Columns: Code, Course, L-T-P, Credits, Syllabus.
  - Lab rows carry `<span class="cx-lab">Lab</span>`.
  - Each table ends with a `<tfoot>` total "Semester total (K courses)" and the credit sum, written as the official values sum. Integers print without ".0".
  - "View syllabus" links to `/Academic/Syllabus/?id=ID&sid=SID`.
- **Lists:** `<details class="cx-tile">` each, with a summary of the official title and the course count, the same table inside, and `<input class="cx-filter" type="search">` with a label "Filter this list".
- **Outcomes:** `<details class="cx-tile">` with a two-column table, "No." and the outcome text.
- **Other programmes in the department:** `ul.cx-tiles` of links.
- **Hub:**
  - Band: `.cx-main` contains `<form class="cx-search" role="search">`, with label "Search programmes and courses", `input#cxQ` and a "Search" button. Number tiles are 17 B.Tech, 36 M.Tech, 20 Departments and 3,644 Course syllabi, each linking `?level=` or `#depts`.
  - Level chips: `<div class="cx-chips">` buttons with `aria-pressed`. Labels: All, B.Tech, Dual degree, Integrated M.Sc, M.Tech, Part-time M.Tech, M.Sc, "MBA, MA and more".
  - `<ul class="cx-plist" id="cxList">` lists all 89 programme tiles as links, with `data-level`, `data-dept` and `data-q` (lower-case name, level and department).
  - `<section id="cxCourses" hidden>` holds course results.
  - `<section id="depts">` holds 20 `<details class="cx-tile">`, one per department, with the count and the programme links.
- **Forwarder:** the full list of 89 links. An inline script parses `id` from `location.search.replace(/amp;/g, "")`, looks it up in an inline `{id: slug}` map, and calls `location.replace`.
- **Syllabus shell:**
  - `<div id="cxSyl" aria-live="polite">`.
  - `<noscript>` link to the official page.
  - An empty-state paragraph used when the sid is unknown: "This syllabus could not be found. Browse all programmes." with a link to the hub.

- [ ] **Step 1: Failing tests** (`test_pages.py`)
  - Biomedical B.Tech page:
    - Contains 8 `<section class="cx-semtab"` and 8 `<caption>Semester`.
    - Contains "Credits in the plan", and `98` inside `.cx-num-n`.
    - Contains `<span class="cx-lab">Lab</span>` 19 times.
    - Contains `/Academic/Syllabus/?id=1&amp;sid=5682`.
    - Contains `Last reviewed <time datetime="2026-12-10">`.
    - Contains no `data-viewer`.
  - Page for id 164 (part-time) has no `cx-sems` and no "Credits in the plan".
  - Hub has 89 `class="cx-pl"` items and 20 department `<details`.
  - Forwarder's map has 89 keys.
  - No generated page contains `#4a0f0f`, `#fdf3f3`, `#2f5d50` or `#8a4a14`.
  - Every `href="/…"` in the generated pages points at an existing file or folder under `nitrkl/`. Query strings are ignored.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement `shell.py`, `pages.py` and `build.py`.**
  - `python tools/curriculum/build.py` runs emit then pages and prints counts.
  - All text is HTML-escaped, except outcome `<b>`.
- [ ] **Step 4: Run** the tests and `python tools/curriculum/build.py`. Expected: PASS. The build prints `92 pages`.
- [ ] **Step 5: Commit** the tools, the generated pages and `redesigned.txt`, with the message "Curriculum: hub, programme pages, forwarder, syllabus shell".

### Task 4: Stylesheet and script

**Files:**
- Create: `nitrkl/assets/site/curriculum.css`, `nitrkl/assets/site/curriculum.js`
- Test: scratchpad `tour/cx_tests.mjs`. Base `http://127.0.0.1:3010`, served by `python -m http.server 3010 -d nitrkl`, with the same timeouts as `fs_tests.mjs`.

**Interfaces:**
- Consumes: the markup contract from Task 3 and the JSON shapes from Task 2.
- `curriculum.js` exposes nothing global. It runs `hub()`, `programme()` or `syllabus()` depending on which root element exists (`#cxList`, `.cx-sems` or `#cxSyl`).

**Behaviour:**
- **Hub:**
  - Typing filters `#cxList` by every query word against `data-q`, together with the pressed chip.
  - The address updates with `history.replaceState` (`?q=&level=`); it is read on load.
  - "/" focuses `#cxQ` unless the focus is already in a field.
  - On first focus of the search, `courses.json` loads. Course results then show in `#cxCourses` as a table (Code, Course, L-T-P, Credits, Taught in, Syllabus), up to 50 rows, with a "Showing 50 of N" line.
  - Matching:
    - Lower-case and strip spaces in codes ("ma 1003" finds MA1003).
    - Digits-only queries match the number part of the code.
    - Each word may be off by one letter (edit distance ≤ 1) when it is 5 letters or longer.
  - When nothing matches: "No programmes or courses match "X"." followed by the 3 programme names closest by edit distance as links.
  - `<mark>` highlights matched text.
- **Programme page:**
  - With script, only the semester in the hash (default 1) shows.
  - `.cx-sem[aria-current="true"]` marks the active semester.
  - A "Show all" button toggles all tables.
  - `.cx-filter` hides rows that don't match and updates a count beside it.
  - Without script, every semester shows.
- **Syllabus page:**
  - Read `sid` and `id` from `location.search.replace(/amp;/g, "")`. Fetch `syl/b<sid%256>.json`. When `id` is missing or not in `in`, use the first entry of `in`. Then fetch `p/<id>.json`.
  - Render the Bento band: code and nature eyebrow, name, "Semester N of Programme, Level" (or "Course list of …" when the semester is 0), and a "Print syllabus" button.
  - Tiles:
    - Credits;
    - Hours (only when every module has hours);
    - L-T-P;
    - "Programmes teach it" (count of distinct ids in `in`).
  - Modules: `ol.cx-mods`, with hours and a bar whose width is hours ÷ maximum hours. The bar carries `aria-hidden` because the hours are given as text. Otherwise `raw_syllabus` goes in one tile.
  - Then Course objectives, Course outcomes (`.cx-co` tiles) and Essential/Supplementary reading (`ol`). Each part shows only when it is non-empty.
  - "Also taught in": a list of links to each programme page and semester.
  - Previous/next links come from `p/<id>.json`, within the same semester.
  - `document.title` becomes "CODE: Name | NIT Rourkela", and the meta description is set.
- **CSS:**
  - `:root` overrides for these pages only: `--cin-d:#771D1D; --cin-6:#FCDADA; --ink-2:#150202; --grey-3:#606060`.
  - Tile radius 12 px. Grid gap 10 px.
  - The band grid is `1.7fr 1fr 1fr` with `grid-auto-rows:minmax(92px,auto)`. It becomes one column at ≤ 640 px, and the semester nav becomes a 1-column list there.
  - Table rules as in the Global Constraints. `@media print` hides the band actions, chips, search and nav, and shows every semester table.

- [ ] **Step 1: Write `cx_tests.mjs` checks** (each prints PASS/FAIL):
  1. Hub: typing "biomed" leaves 2 programme tiles visible (B.Tech and M.Tech).
  2. Hub: pressing chip "B.Tech" leaves 17 tiles.
  3. Hub: "1003" shows a course row for MA1003.
  4. Hub: "thermodynamcs" still finds at least 1 course with "Thermodynamics" in the name.
  5. Hub: "zzzz" shows the no-match text and 3 suggestion links.
  6. Hub: `?q=civil&level=mtech` on load pre-fills the search and presses the M.Tech chip.
  7. Biomedical page: 1 visible `.cx-semtab`. Clicking Semester 4 shows `#sem-4`. "Show all" shows 8.
  8. Biomedical page: elective filter "bio" reduces the row count.
  9. Page for id 164: no `.cx-sems` and the elective tables are present.
  10. `/Academic/Curriculum/?id=1` ends at `/Academic/Curriculum/biomedical-engineering-btech/` within 2 s. So does `?id=1&amp;x=1`.
  11. `/Academic/Syllabus/?id=1&sid=8243`: band shows "Mathematics - I", tiles 3, 36, 3-0-0 and 26, 3 module items, previous "EC1000", next "PH1005".
  12. `/Academic/Syllabus/?sid=5682` (no id) renders EC1000 with a programme context.
  13. Unknown sid `?sid=1` shows the not-found message with a hub link.
  14. At 320, 375, 768 and 1366 px, `scrollWidth - clientWidth <= 0` on the hub, the Biomedical page and the MA1003 syllabus, ignoring the scrollbar.
  15. No console errors on any of the above.
  16. Computed colours: every element's `color` and `background-color` on these three pages is in the allowed list, transparent, or inherited from the shared header/footer. Check `main#main` only.
- [ ] **Step 2: Run** `node cx_tests.mjs`. Expected: FAIL (no CSS/JS yet).
- [ ] **Step 3: Implement `curriculum.css` and `curriculum.js`.**
- [ ] **Step 4: Run** `node cx_tests.mjs`. Expected: 16 PASS.
- [ ] **Step 5: Commit** `curriculum.css` and `curriculum.js` with the message "Curriculum: Bento styles and explorer script".

### Task 5: Full check and polish

**Files:** fixes only, in the files above.

- [ ] **Step 1:** `MSYS_NO_PATHCONV=1 python scratchpad/final_html.py` on the hub, the Biomedical page, the page for id 164, the forwarder and the syllabus page. Expected: only the known shared findings (nitrkl-accessibility-card, the 5 links without text, no aria-current page).
- [ ] **Step 2:** Screenshots with `shots.mjs` at 375 and 1366 of the hub, Biomedical, id 164 and MA1003, using a `?v=1` cache-buster and the PRE pop-up removal. Look at each one; fix anything off.
- [ ] **Step 3:** Print preview to PDF (A4) of the Biomedical page. All 8 tables are present and no tiles or buttons appear.
- [ ] **Step 4:** Link sweep. Every `/Academic/Curriculum/<slug>/` and every `/Academic/Syllabus/?id=&sid=` in the generated pages resolves, through the data files for sids. All 25 site pages that link to `?id=N` (`grep -rl "Academic/Curriculum/?id=" nitrkl`) map to a known id.
- [ ] **Step 5:** `git ls-files` case check for any media path in the new pages. Run `python -m unittest discover tools/curriculum`. Expected: all PASS.
- [ ] **Step 6: Commit** the fixes with the message "Curriculum: checks and fixes". No push.
