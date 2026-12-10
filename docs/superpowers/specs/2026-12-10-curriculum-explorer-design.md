# Curriculum and Syllabi explorer: design

Date: 10 Dec 2026. Branch `redesign/students`. First part of the Students section redesign.

## Intent

Students is the most visited section of the NIT Rourkela site. The user wants it to be the best work so far: "go fully creative and build extraordinary, even better than the last 4 sections". Curriculum and Syllabi comes first.

Most visitors want one of three things:
- **Current students:** what they study this semester, and a course's syllabus before an exam.
- **Applicants:** what a programme teaches across all its years.
- **Course lookup:** a course by code (for example "MA1003") or by topic.

Today all three mean clicking through plain tables.

## What exists (all official content, kept in full)

- **Hub** `/Academic/CurriculaSyllabi/`: 20 department drop-downs, each a table of programmes. There are 89 programmes in all:
  - 17 B.Tech, 36 M.Tech, 16 part-time M.Tech, 7 M.Sc.;
  - 4 B.Tech–M.Tech dual degree, 4 integrated M.Sc.;
  - one each of B.Arch., MA, MURP, MBA and Executive MBA.
- **Programme pages** `/Academic/Curriculum/?id=N`: Programme Outcomes, Educational Objectives and Specific Outcomes. Then one table per semester (code, name, L-T-P, credits, syllabus link), and lists of electives, minor-degree courses and electives from other departments.
  - Today a single page fills itself in from `_q/academic-curriculum`.
  - 25 other pages link to these addresses (department "Curricula" pages, UG/PG Programme pages).
- **Syllabus pages** `/Academic/Syllabus/?id=N&sid=M`: one per course, 3,644 in all. Each holds the course details (L-T-P/C, nature), modules with hours, and textbooks; 781 also have course outcomes.
  - The saved copy has damaged characters ("Fick�s"). The official site has them right, except Greek letters, which are "?" on the official site itself.

## Goals

1. **Hub:** let anyone find their programme or any course within seconds, on a phone.
2. **Programme pages:** show a programme as a journey through its semesters, not a stack of tables.
3. **Syllabus pages:** make a syllabus easy to read and print.
4. **Search:** programme pages are real pages that Google and the site search can find.
5. **Old links:** every old address keeps working.

## Non-goals and anti-goals

- **Content:** don't change, shorten, merge or de-duplicate any official content. Repeated courses stay repeated (standing rule: "keep all those even if repeat").
- **Other sections:** don't edit department pages or anything outside this section. Old links are handled by forwarding.
- **Number bands:** no number bands on every page. The user said "use counters only where needed". Figures appear only where they tell the student something (credits per semester, total credits).
- **Page weight:** the hub must not load the 3,644-course list until someone searches for a course.
- **Look:** don't copy the official look. Take ideas only.

## Approaches considered

- **A. Real pages (chosen by the user):**
  - One HTML page per programme, at a readable address, with the content in the page.
  - `?id=N` forwards to it instantly.
  - The syllabi render from cleaned data in one shared page, so the repository doesn't take on 3,644 more pages.
  - Programmes and courses are added to site search.
- **B. One-page app:** hub, programme and syllabus each fill themselves in from data, as today. Quicker, but search engines and site search can't see the programmes, and without scripts the page shows "Loading…".

## Design

### Data (built by a scratchpad generator, `scratchpad/cs/`)

- **Fresh crawl:** re-fetch the 89 official programme pages and the 3,644 official syllabi (polite: about 6 at a time), so the characters come out right.
- **Parse into clean data:**
  - `_q/curriculum/programmes.json`: id, slug, name, level, years, department, semesters (courses: code, name, L-T-P, credits, sid), electives, minors, other-department electives, POs, PEOs, PSOs. Each course is stored as given, with nothing merged.
  - `_q/curriculum/courses.json`: a small search index. For each sid: code, name, L-T-P, credits, and where it appears (programme and semester). It's loaded only when the course search is used.
  - `_q/curriculum/syl/<bucket>.json`: syllabi grouped as today (256 buckets). Each holds nature, modules (title, text, hours), outcomes, textbooks and reference books, kept as given.
- **Courses that won't fetch:** if an official syllabus doesn't answer, keep our saved copy and flag it in the build report.

### Addresses

- **Programmes:** `/Academic/Curriculum/<slug>/`, for example `/Academic/Curriculum/biomedical-engineering-btech/`. Slug = name + level (+ "part-time" where it applies).
- **Old programme links:** `/Academic/Curriculum/index.html` keeps a script that reads `?id=N` and forwards with `location.replace`. It also holds a plain list of all 89 programmes for anyone whose browser blocks scripts.
- **Syllabi:** the address stays `/Academic/Syllabus/?id=N&sid=M`.

### Hub: `/Academic/CurriculaSyllabi/`

```
 CURRICULA AND SYLLABI                    89 programmes · 20 departments · 3,644 courses
 ┌ Find your programme ────────────────────────────────────────────┐
 │ [ Search: "computer", "M.Tech structural"… ]                     │
 │ ( All ) ( B.Tech ) ( Dual degree ) ( Int. M.Sc ) ( M.Tech )       │
 │ ( Part-time M.Tech ) ( M.Sc ) ( Architecture, planning, MBA, MA ) │
 └──────────────────────────────────────────────────────────────────┘
 [card] BM · B.Tech · 4 years · 8 semesters · 160 credits   → Biomedical Engineering
 [card] …
 ┌ Look up any course ──────────────────────────────────────────────┐
 │ [ "MA1003" or "thermodynamics" ]                                  │
 │ MA1003  Mathematics - I  3-0-0 · 3 cr   In: 17 B.Tech, sem 1 → Syllabus │
 └──────────────────────────────────────────────────────────────────┘
 Browse by department: 20 tiles (Engineering / Sciences / Humanities and Management), each opening its programmes.
```

- **Programme finder:** searches as you type, with level chips. The state lives in the address (`?q=`, `&level=`), so results can be shared.
- **Course lookup:** loads `courses.json` on first focus. It matches code or name and highlights the match. Each result shows where the course sits, plus a Syllabus link.
- **Department tiles:** each shows its programme count and opens a short list of its programmes.

### Programme page: `/Academic/Curriculum/<slug>/`

```
 BIOMEDICAL ENGINEERING · B.Tech · 4 years · Dept. of Biotechnology and Medical Engineering
 160 credits over 8 semesters · 62 courses · 18 laboratories
 ┌ Your journey ─────────────────────────────────────────────────────┐
 │ Year 1        Year 2        Year 3        Year 4                  │
 │ [S1 21cr][S2 22cr][S3 ..][S4 ..][S5 ..][S6 ..][S7 ..][S8 ..]       │  ← click a semester
 │  ███▒▒        theory / lab credit mix bar under each               │
 └────────────────────────────────────────────────────────────────────┘
 Semester 1 · 21 credits
  EC1000  Basic Electronics Engineering   L3 T0 P0   3 cr   Syllabus →
  …
 Electives (searchable) · Minor degree courses · Electives from other departments
 Programme outcomes · Educational objectives · Specific outcomes (fold-outs)
 Other programmes in this department
```

- **Content in the page:** every semester is written into the HTML. The script only adds the timeline interaction, "show one semester / show all", and the filters on the elective lists.
- **Theory or lab:** a course counts as a lab when L = 0 and P > 0; otherwise it's theory. The credit-mix bar uses this.
- **Printing:** a print layout gives a clean one-programme plan.

### Syllabus page: `/Academic/Syllabus/?id=N&sid=M`

```
 ← Biomedical Engineering · Semester 1
 EC1000  Basic Electronics Engineering        Theory · L3 T0 P0 · 3 credits · 40 hours
 ● Module 1 ───────── 8 h   text…
 ● Module 2 ───── 6 h       text…               (hours drawn to scale)
 Course outcomes · Essential reading · Supplementary reading
 Also taught in: 16 other programmes (list)
 ‹ Previous course in Semester 1      Next course in Semester 1 ›
```

- **How it renders:** from the course's syllabus bucket plus `programmes.json`, which supplies the context, "also taught in" and the previous/next links.
- **Page title and description:** set by the script.
- **Printing:** print-friendly.

### Look and shared parts

- **Same building blocks as the earlier sections:** the `ix-` sections, `pj-meta`, the eyebrow and title style. Where those use colours outside DBIM, the new stylesheet overrides them for these pages.
- **One new stylesheet and script:** `assets/site/curriculum.css` and `curriculum.js`.
- **One colour group:** every department uses the same Cinnamon Red group. Departments are told apart by name and code, never by colour.
- **Motion:** nothing moves on its own. Hover and focus changes only, and those are turned off when reduced motion is on.
- **Phone:** the metro line turns vertical. Each semester is a full-width row you tap to open its courses, so nothing scrolls sideways.

## DBIM v3 (Jan 2025) and GIGW 3.0: binding rules for these pages

These come from the two PDFs in the repo root (`dbim.pdf`, `gigw.pdf`). Where anything else in this document disagrees, these rules win.

**Colour (DBIM 2.1, 2.2, 4.4)**
- **Cinnamon Red group, exactly five shades:** #771D1D (key), #A72626, #D75151, #FAAAAA, #FCDADA.
- **Functional palette:** white #FFFFFF, Linen #EBEAEA, Deep Earthy Brown #150202 (text), and greys #C6C6C6, #8E8E8E, #606060. The status colours (#198754, #FFC107, #DC3545) are for status messages only.
- **Not allowed:** the site's other tones (#4A0F0F, #FDF3F3, #3D2A2A, #5C5050) and any other hue.
- **Gradients:** only between two shades of the Cinnamon group.
- **Which text goes where (DBIM Fig. 17):**
  - White text only on #771D1D and #A72626.
  - Brown #150202 or key-colour text on white, Linen, #FAAAAA and #FCDADA.
  - No text on #D75151.
- **Contrast (GIGW 5.2.14, 5.2.18):** text at least 4.5:1. Chart parts and control edges at least 3:1 against what is next to them.
- **Not by colour alone (GIGW 5.2.12):** theory and lab are told apart by shape and a "Lab" tag as well as shade, and counts are written out.

**Type (DBIM 4.1, 4.3, 4.5)**
- **Typeface:** Noto Sans only.
- **Desktop sizes:** H1 36, H2 24, H3 20, paragraph 16 / 14, small 12 px.
- **Mobile sizes:** 24, 20, 16, 14 / 12, 10 px.
- **Line height:** 1.2 to 1.5.
- **Alignment and case:** body text left-aligned. No capitals for long sentences; short labels only.

**Tables (DBIM 4.1.1, GIGW 5.1.19)**
- **Real tables:** every course list is a real `<table>` with a caption and `th scope`. The metro rail is drawn on the table's first column.
- **Alignment:** text left, numbers right, column headings centred.

**Buttons and links (DBIM 4.5)**
- **Labels:** at most 3 words ("View syllabus", "Search", "Print plan").
- **Sizing:** one size and padding everywhere.
- **States:** distinct enabled, hover, focus and disabled styles.
- **Hover:** a noticeable change on everything clickable.

**Icons (DBIM 3.3, 3.7)**
- **Style:** one style, line icons, as the site already uses.
- **Colour:** key colour or white only.
- **Sizes:** 24, 32, 48 or 64 px. Never stretched.
- **Labels:** paired with a text label for significant actions.

**Layout and motion (GIGW 5.2.17, 5.2.19, 5.2.20, 5.2.25, 5.2.26)**
- **Reflow:** no sideways scrolling at 320 px.
- **Text spacing:** nothing breaks when a user's text spacing is increased.
- **Tooltips:** dismissible and hoverable.
- **No motion:** no blinking or auto-moving content.

**Every page (GIGW 5.1.5, 5.1.16 to 5.1.18, 5.1.20, 5.4.4, 5.4.7, 5.4.9)**
- **Last reviewed date:** shown on the page, day before month ("10 December 2026").
- **Head tags:** a proper `<title>`, `lang`, meta description and keywords.
- **Minimum content:** a link home and to the parent section (breadcrumb), ownership, and a Contact us link. The site's header and footer already supply these.
- **Without styles:** readable with styles switched off. The programme pages are real HTML, so they are.
- **Print:** prints cleanly on A4.
- **Off-site links:** marked as leaving the site.
- **Formats:** no broken links; syllabi are HTML, not scanned PDFs.

**Search (DBIM 9)**
- **Filters:** level and department.
- **Spelling:** tolerant of small spelling slips and of codes typed without the letters ("1003").
- **No results:** suggestions when nothing matches.
- **Empty search:** a sensible empty state.
- **Related courses:** shown with results.

**Images (DBIM 6.1)**
- **Format and size:** WEBP or JPG. Banners under 500 KB, thumbnails under 100 KB.
- **Alt text:** meaningful and under 140 characters, never "image of".

### Site search

Add 89 programme entries and one entry per course code (`t` = "MA1003 Mathematics - I", `u` = the syllabus link, `s` = "Curriculum") to `_q/search.json`, in its existing format.

## Checks before it's called done

- **Links and data:** every programme page and every syllabus link resolves (local and `courses.json`). All 89 old `?id=` addresses forward correctly. The course count matches the official 3,644.
- **In Chrome:** the finder, chips, course lookup, timeline, print view and syllabus pages, at 375, 768 and 1366 px. No sideways overflow, contrast passes, no console errors.
- **HTML check:** `final_html.py` on the hub plus a sample of programme pages.
- **Before push:** media paths are checked case-sensitively against `git ls-files` (Vercel is case-sensitive).

## Left to the builder

The exact slugs, department colours, chip groupings for the rarer degrees, and how long module text wraps.
