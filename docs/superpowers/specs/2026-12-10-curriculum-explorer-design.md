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

**Look (user picked Bento):** these were redrawn to DBIM v3 and GIGW 3.0 before choosing.
- **Metro line:** semesters as stations on a line.
- **Bento grid:** app-like tiles with semester rings. The user picked this one.
- **Dark immersive:** dropped, because a dark, glowing, moving page can't meet DBIM or GIGW.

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

### Chosen look: Bento grid (user's pick, 10 Dec 2026)

Every page opens with a **bento band**:
- **Main tile:** a large gradient tile (#771D1D to #A72626, white text) holding the title and up to two actions.
- **Number tiles:** four number tiles beside it, in #771D1D, #A72626, white with a Linen outline, and #FCDADA, with text colours per DBIM Fig. 17.
- **Content:** below the band it continues in tiles with 12 px corners, and every list is a real table.
- **Phones:** the tiles stack into one column.
- **Mockups:** `.superpowers/brainstorm/…/content/directions-v5.html` (hub) and `bento-pages-v2.html` (programme and syllabus).

### Hub: `/Academic/CurriculaSyllabi/`

```
 ┌───────────────────────────────┐┌──────────┐┌──────────┐
 │ Find your programme           ││ 17       ││ 36       │
 │                               ││ B.Tech   ││ M.Tech   │
 │ [ Search programmes or        │├──────────┤├──────────┤
 │   courses               / ]   ││ 20       ││ 3,644    │
 └───────────────────────────────┘│ Depts    ││ Syllabi  │
                                  └──────────┘└──────────┘
 ( All ) ( B.Tech ) ( Dual degree ) ( Integrated M.Sc ) ( M.Tech ) ( Part-time M.Tech ) ( M.Sc ) ( MBA, MA and more )
 Programme results as tiles: name · level · years · department → programme page
 Course results (when the search looks like a course): table of code · name · L-T-P · credits · where taught · View syllabus
 Browse by department: 20 tiles, each with its programme count, opening a short list of its programmes
 Last reviewed: <date>
```

- **One search box** finds both programmes and courses. Typing "/" focuses it.
  - Programmes are matched from data in the page.
  - `courses.json` loads on first focus.
  - Matches are highlighted.
- **Level chips:** each is a pressed/unpressed button. The search and level live in the address (`?q=`, `&level=`), so results can be shared.
- **Search quality (DBIM 9):**
  - Tolerates small spelling slips, and codes typed without the letters ("1003").
  - When nothing matches, offers suggestions (nearest programmes and courses).
  - When the box is empty, shows popular programmes.
- **Number tiles:** link to the matching filter (for example 17 B.Tech opens the B.Tech list).

### Programme page: `/Academic/Curriculum/<slug>/`

```
 Home / Academics / Curricula and Syllabi / Biomedical Engineering, B.Tech
 ┌ B.TECH · 4 YEARS ─────────────┐┌ 8 Semesters ┐┌ 98 Credits in the plan ┐
 │ Biomedical Engineering        │├ 44 Courses ─┤├ 19 Laboratories ───────┤
 │ Dept. of Biotech. and Med. Engg│
 │ [Print plan] [Department]     │
 └───────────────────────────────┘
 Year 1   [ring 18 · Semester 1 · 5 theory, 3 labs] [ring 21 · Semester 2 · 6 theory, 2 labs]
 Year 2   [Semester 3] [Semester 4]   … Year 3, Year 4 (or 1 to 5 years, as the programme has)
 Semester 1 · 18 credits                                Showing 1 of 8 · Show all
 ┌ Code │ Course │ L-T-P │ Credits │ Syllabus ┐   real <table>, headings centred, numbers right
 │ EC1000 │ Basic Electronics Engineering │ 3-0-0 │ 3 │ View syllabus │
 │ PH1070 │ Physics Laboratory [Lab] │ 0-0-3 │ 2 │ View syllabus │
 └ Semester total (8 courses) │ 18 ┘
 [Electives] [Minor degree courses] [Electives from other departments] [Programme outcomes]  tiles
 Other programmes in this department (tiles)
 Last reviewed: <date>
```

- **Content in the page:** every semester's table is written into the HTML.
  - Without scripts, all semesters show in order.
  - With scripts, picking a semester ring tile shows that one; "Show all" brings back the full plan.
- **Semester ring:**
  - It shows theory credits in #771D1D and lab credits in #D75151, split by white gaps for 3:1 contrast.
  - The count is also written out in words.
  - A course counts as a lab when L = 0 and P > 0.
- **The four number tiles** are computed from the official tables, with nothing added:
  - semesters;
  - credits summed across the semesters;
  - courses;
  - laboratories.
  - If the official data lists a total credit figure, that figure is shown as given instead.
- **Elective, minor and outcome tiles:** each opens its full list in place. Electives get a filter box.
- **Printing:** the print layout gives every semester's table on A4, with no tiles.

### Syllabus page: `/Academic/Syllabus/?id=N&sid=M`

```
 Home / … / Biomedical Engineering, B.Tech / MA1003
 ┌ MA1003 · THEORY ──────────────┐┌ 3 Credits ┐┌ 36 Hours ───────────────┐
 │ Mathematics - I               │├ 3-0-0 L-T-P┤├ 26 Programmes teach it ─┤
 │ Semester 1 of Biomedical Engg │
 │ [Print syllabus]              │
 └───────────────────────────────┘
 Modules: one tile each, hours as a number plus a bar to scale (the longest module = full bar)
   16 h  Module 1  Differential Calculus — full official text
 Course objectives · Course outcomes (CO tiles) · Essential reading · Supplementary reading
 Also taught in: 25 other programmes (list with links)
 ‹ Previous: EC1000                                    Next: PH1005 ›
 Last reviewed: <date>
```

- **How it renders:** from the course's syllabus bucket plus `programmes.json`, which supplies the context, "also taught in" and the previous/next links within the semester.
- **Hours:** the sum of the module hours, shown only when every module states its hours.
- **Module text:** shown in full, exactly as official. The mockup shortens it only to fit.
- **Missing data:** a course with no modules, outcomes or books simply leaves out that part. Nothing is invented.
- **Page title and description:** set by the script.
- **Printing:** print-friendly on A4.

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
