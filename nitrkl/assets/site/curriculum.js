/* NIT Rourkela: Curricula and Syllabi explorer. Runs one of hub(), programme() or syllabus(), by which root is on the page.
   Data: /_q/curriculum/ (programmes.json, courses.json, p/<id>.json, syl/b<sid % 256>.json). Exposes nothing global. */
(function () {
  "use strict";
  var DATA = "/_q/curriculum/";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var esc = function (s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; });
  };
  var getJSON = function (u) {
    return fetch(u).then(function (r) { if (!r.ok) throw new Error(r.status + " " + u); return r.json(); });
  };
  var params = function () { return new URLSearchParams(location.search.replace(/amp;/g, "")); };
  var levelLabel = function (lv) {
    return { "B.Tech. M.Tech Dual Degree": "B.Tech. and M.Tech. dual degree", "Part-Time M.Tech.": "Part-time M.Tech." }[lv] || lv;
  };

  /* ---------- gentle motion: tiles fade up each time they scroll into view (down or back up); numbers count up once ---------- */
  var still = !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
  var io = !still && "IntersectionObserver" in window ? new IntersectionObserver(function (es) {
    es.forEach(function (e) { e.target.classList.toggle("cx-in", e.isIntersecting); });
  }, { rootMargin: "0px 0px -24px 0px", threshold: 0 }) : null;
  if (io) document.documentElement.classList.add("cx-js");
  var REVEAL = ".cx-band > *, .cx-lvs > li, .cx-plist > li, .cx-yr-g, .cx-depts > .cx-tile, .cx-sec > .cx-tile, .cx-tiles > li, " +
    ".cx-mods > li, .cx-co, .cx-raw, .cx-note, .cx-read > li, .cx-pn > a, .cx-ranks > li, .cx-gate, .cx-quote, .cx-progs > .cx-tile, .cx-steps > li, .cx-txt > .cx-note, " +
    ".cx-docs > li, .cx-now > li, .cx-rl > li, .cx-people > li, .cx-schs > details, " +
    ".hc-calls > li, .hc-facts > li, .hc-facs > li, .hc-week > li, .hc-hours > li, .hc-staffs > li, .hc-addr, .hc-notes > li, " +
    ".lg-duties > li, .lg-evs > li, " +
    ".ss-passes > li, .ss-rules > li, .ss-card, .pd-facts > li, .pd-scope > li, .pd-bs > details, .pd-pjs > li, .te-lims > li, " +
    ".dp-quick li, .dp-stats > li, .dp-vm-c, .dp-pgs > li, .dp-evs > li, .dp-pjs > li, .dp-lis > li, .dp-labs > li, .dp-flow > li, " +
    ".dp-curs > li, .dp-hubs > li, .dp-jump li, .dp-pcs > li, .dp-quote";
  function reveal(root) {
    if (!io) return;
    $$(REVEAL, root).forEach(function (el, i) {
      if (el.classList.contains("cx-rv")) return;
      el.classList.add("cx-rv");
      el.style.setProperty("--cx-d", (i % 6) * 0.06 + "s");
      io.observe(el);
    });
  }
  window.addEventListener("beforeprint", function () {
    $$(".cx-rv").forEach(function (el) { el.classList.add("cx-in"); });
    $$("details.cx-prog, details.cx-sch").forEach(function (d) { d.open = true; });
  });
  // band numbers count up once on load; screen readers get the final value from aria-label meanwhile
  function countUp(root) {
    if (still) return;
    $$(".cx-band .cx-num-n", root).forEach(function (el) {
      var txt = el.textContent, end = parseInt(txt.replace(/,/g, ""), 10);
      if (!/^[\d,]+$/.test(txt) || end < 10) return;
      var t0 = null, comma = txt.indexOf(",") >= 0;
      el.setAttribute("aria-label", txt);
      requestAnimationFrame(function step(t) {
        if (t0 === null) t0 = t;
        var k = Math.min(1, (t - t0) / 700), v = Math.round(end * (1 - Math.pow(1 - k, 3)));
        el.textContent = comma ? v.toLocaleString("en-IN") : String(v);
        if (k < 1) requestAnimationFrame(step);
        else { el.textContent = txt; el.setAttribute("aria-label", txt); }
      });
    });
  }

  /* ---------- matching ---------- */
  // true when a and b differ by at most one insertion, deletion or substitution
  function within1(a, b) {
    if (a === b) return true;
    var la = a.length, lb = b.length;
    if (Math.abs(la - lb) > 1) return false;
    var i = 0, j = 0, d = 0;
    while (i < la && j < lb) {
      if (a[i] === b[j]) { i++; j++; continue; }
      if (++d > 1) return false;
      if (la > lb) i++; else if (lb > la) j++; else { i++; j++; }
    }
    return d + (la - i) + (lb - j) <= 1;
  }
  function distance(a, b) {
    var prev = [], cur, i, j;
    for (j = 0; j <= b.length; j++) prev[j] = j;
    for (i = 1; i <= a.length; i++) {
      cur = [i];
      for (j = 1; j <= b.length; j++) cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      prev = cur;
    }
    return prev[b.length];
  }
  var words = function (q) { return q.toLowerCase().split(/[^a-z0-9.]+/).filter(Boolean); };
  // one query word against a text (lower case) and its words: substring, or off by one letter when 5+ letters long
  function wordHits(w, text, textWords) {
    if (text.indexOf(w) >= 0) return true;
    if (w.length < 5 || /\d/.test(w)) return false;
    for (var i = 0; i < textWords.length; i++) if (within1(w, textWords[i])) return true;
    return false;
  }
  // wrap the parts of text that match the query words in <mark>
  function highlight(text, ws) {
    var parts = ws.filter(function (w) { return w.length > 1; }).map(function (w) { return w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); });
    if (!parts.length) return esc(text);
    var re = new RegExp("(" + parts.join("|") + ")", "gi");
    return String(text).split(re).map(function (s, i) { return i % 2 ? "<mark>" + esc(s) + "</mark>" : esc(s); }).join("");
  }

  /* ---------- hub ---------- */
  function hub() {
    var q = $("#cxQ"), list = $("#cxList"), count = $("#cxCount"), none = $("#cxNone");
    var items = $$(".cx-pl", list), chips = $$(".cx-chip");
    var cSec = $("#cxCourses"), cBody = $("#cxCT"), cN = $("#cxCN");
    var courses = null, progs = null, loading = null;
    // departments and level cards are for browsing; while searching they step aside so results sit under the search box
    var browse = [$("#depts"), $("#cxLvH") && $("#cxLvH").closest("section")].filter(Boolean);
    items.forEach(function (li) {
      li._name = $(".cx-pl-n", li).textContent;
      li._q = li.getAttribute("data-q");
      li._w = words(li._q);
    });
    var level = function () { var c = $(".cx-chip[aria-pressed='true']"); return c ? c.getAttribute("data-level") : "all"; };

    function load() {
      if (!loading) {
        loading = getJSON(DATA + "courses.json").then(function (d) {
          progs = d.p;
          courses = d.c.map(function (c) {
            var name = c[2].toLowerCase();
            return { sid: c[0], code: c[1], name: c[2], ltp: c[3], credits: c[4], in: c[5], k: c[1].toLowerCase().replace(/\s+/g, ""), n: name, w: words(name) };
          });
          render();
        }).catch(function () { loading = null; });
      }
      return loading;
    }

    function courseMatches(ws, joined) {
      var out = [];
      for (var i = 0; i < courses.length; i++) {
        var c = courses[i], rank = 2;
        var ok = joined.length > 2 && c.k.indexOf(joined) >= 0;
        if (ok) rank = c.k === joined ? 0 : 1;
        else {
          ok = ws.every(function (w) {
            if (/^\d+$/.test(w)) return c.k.replace(/^[a-z]+/, "").indexOf(w) >= 0;
            return c.k.indexOf(w) >= 0 || wordHits(w, c.n, c.w);
          });
        }
        if (ok) out.push([rank, c]);
      }
      out.sort(function (a, b) { return a[0] - b[0] || (a[1].code < b[1].code ? -1 : a[1].code > b[1].code ? 1 : 0); });
      return out.map(function (x) { return x[1]; });
    }

    function taughtIn(c) {
      var ids = [];
      c.in.forEach(function (x) { if (ids.indexOf(x[0]) < 0) ids.push(x[0]); });
      var p = progs[ids[0]];
      var first = p ? esc(p[0] + ", " + levelLabel(p[1])) : "";
      return { id: ids[0], html: first + (ids.length > 1 ? " and " + (ids.length - 1) + " more" : "") };
    }

    function render() {
      var raw = q.value.trim(), ws = words(raw), lv = level(), shown = 0;
      browse.forEach(function (sec) { sec.hidden = !!raw; });
      items.forEach(function (li) {
        var ok = (lv === "all" || li.getAttribute("data-level") === lv) &&
          ws.every(function (w) { return wordHits(w, li._q, li._w); });
        li.hidden = !ok;
        $(".cx-pl-n", li).innerHTML = ok && ws.length ? highlight(li._name, ws) : esc(li._name);
        if (ok) shown++;
      });
      count.textContent = shown === items.length ? "Showing all " + items.length + " programmes"
        : shown ? "Showing " + shown + " of " + items.length + " programmes" : "No programmes match";

      var found = [];
      if (courses && raw.length >= 2) found = courseMatches(ws, raw.toLowerCase().replace(/\s+/g, ""));
      cSec.hidden = !found.length;
      if (found.length) {
        cN.textContent = found.length > 50 ? "Showing 50 of " + found.length + " courses" : "Showing " + found.length + " course" + (found.length === 1 ? "" : "s");
        cBody.innerHTML = found.slice(0, 50).map(function (c) {
          var t = taughtIn(c);
          return "<tr><td><code>" + highlight(c.code, ws) + "</code></td><td>" + highlight(c.name, ws) + "</td><td class=\"cx-n\">" + esc(c.ltp) +
            "</td><td class=\"cx-n\">" + esc(c.credits) + "</td><td>" + t.html + "</td><td><a href=\"/Academic/Syllabus/?id=" + t.id + "&amp;sid=" + c.sid +
            "\">View syllabus<span class=\"cx-sr\"> of " + esc(c.code) + "</span></a></td></tr>";
        }).join("");
      } else cBody.innerHTML = "";

      // the no-match note waits for the courses, so it never flashes up before they are searched
      var empty = !!raw && !shown && !found.length && (!!courses || !loading);
      none.hidden = !empty;
      if (empty) {
        var ql = raw.toLowerCase();
        var near = items.map(function (li) {
          var nm = li._name.toLowerCase(), best = distance(ql, nm);
          words(nm).forEach(function (w) { best = Math.min(best, distance(ql, w)); });
          return [best, li];
        }).sort(function (a, b) { return a[0] - b[0]; }).slice(0, 3);
        none.innerHTML = "<p>No programmes or courses match “" + esc(raw) + "”.</p><p>Closest programmes: " +
          near.map(function (x) {
            return "<a href=\"" + $("a", x[1]).getAttribute("href") + "\">" + esc(x[1]._name) + ", " +
              esc($(".cx-pl-l", x[1]).textContent.split(" · ")[0]) + "</a>";
          }).join("; ") + "</p>";
      }

      var u = new URLSearchParams();
      if (raw) u.set("q", raw);
      if (lv !== "all") u.set("level", lv);
      var s = u.toString();
      history.replaceState(null, "", location.pathname + (s ? "?" + s : "") + location.hash);
    }

    var p = params();
    if (p.get("q")) q.value = p.get("q");
    var startLevel = (p.get("level") || "").replace(/[^a-z-]/g, "");
    if (startLevel && $(".cx-chip[data-level='" + startLevel + "']")) {
      chips.forEach(function (c) { c.setAttribute("aria-pressed", c.getAttribute("data-level") === startLevel ? "true" : "false"); });
    }
    chips.forEach(function (c) {
      c.addEventListener("click", function () {
        chips.forEach(function (o) { o.setAttribute("aria-pressed", o === c ? "true" : "false"); });
        render();
      });
    });
    // level photo cards press the matching chip and take you to the list
    $$(".cx-lv").forEach(function (a) {
      a.addEventListener("click", function (e) {
        var c = $(".cx-chip[data-level='" + a.getAttribute("data-level") + "']");
        if (!c) return;
        e.preventDefault();
        c.click();
        var h = $("#cxProgH");
        h.setAttribute("tabindex", "-1");
        h.scrollIntoView({ behavior: still ? "auto" : "smooth", block: "start" });
        h.focus({ preventScroll: true });
      });
    });
    q.addEventListener("focus", load);
    q.addEventListener("input", render);
    q.form.addEventListener("submit", function (e) { e.preventDefault(); load(); render(); });
    document.addEventListener("keydown", function (e) {
      if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey) return;
      var t = e.target, tag = t && t.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (t && t.isContentEditable)) return;
      e.preventDefault();
      q.focus();
    });
    if (q.value) load();
    render();
  }

  /* ---------- programme page ---------- */
  function programme() {
    var tabs = $$(".cx-semtab"), links = $$(".cx-sem"), all = $("#cxAll"), showing = $("#cxShowing");
    var showAll = false, shown = false;
    function show(n, scroll) {
      var target = $("#sem-" + n) || tabs[0];
      tabs.forEach(function (t) {
        var was = t.hidden;
        t.hidden = !showAll && t !== target;
        t.classList.toggle("cx-swap", false);
        if (was && !t.hidden && shown) { void t.offsetWidth; t.classList.add("cx-swap"); }
      });
      shown = true;
      links.forEach(function (a) {
        if (!showAll && a.getAttribute("href") === "#" + target.id) a.setAttribute("aria-current", "true");
        else a.removeAttribute("aria-current");
      });
      showing.textContent = showAll ? "Showing all " + tabs.length + " semesters" : "Showing semester " + target.id.slice(4) + " of " + tabs.length;
      if (scroll) {
        var r = target.getBoundingClientRect();
        if (r.top < 0 || r.top > window.innerHeight - 120) target.scrollIntoView({ block: "start" });
      }
      return target;
    }
    var fromHash = function () { var m = /^#sem-(\d+)$/.exec(location.hash); return m ? m[1] : tabs[0].id.slice(4); };
    if (tabs.length) {
      links.forEach(function (a) {
        a.addEventListener("click", function (e) {
          e.preventDefault();
          showAll = false;
          all.setAttribute("aria-pressed", "false");
          all.textContent = "Show all";
          var t = show(a.getAttribute("data-sem"), true);
          history.replaceState(null, "", "#" + t.id);
        });
      });
      all.hidden = false;
      all.addEventListener("click", function () {
        showAll = !showAll;
        all.setAttribute("aria-pressed", showAll ? "true" : "false");
        all.textContent = showAll ? "Show one semester" : "Show all";
        show(fromHash(), false);
      });
      window.addEventListener("hashchange", function () { if (/^#sem-\d+$/.test(location.hash)) { showAll = false; show(fromHash(), true); } });
      show(fromHash(), /^#sem-/.test(location.hash));
    }
    $$(".cx-filter").forEach(function (f) {
      var box = f.closest(".cx-tile-b"), rows = $$("tbody tr", box), out = $(".cx-fcount", box);
      rows.forEach(function (r) { r._t = r.textContent.toLowerCase(); r._w = words(r._t); });
      f.addEventListener("input", function () {
        var ws = words(f.value), n = 0;
        rows.forEach(function (r) {
          var ok = ws.every(function (w) { return wordHits(w, r._t, r._w); });
          r.hidden = !ok;
          if (ok) n++;
        });
        out.textContent = ws.length ? n + " of " + rows.length + " courses" : "";
      });
    });
    printButton();
  }

  function printButton() {
    $$("[data-cx-print]").forEach(function (b) {
      if (b._cx) return;
      b._cx = 1;
      b.hidden = false;
      b.addEventListener("click", function () { window.print(); });
    });
  }

  /* ---------- syllabus page ---------- */
  function syllabus() {
    var root = $("#cxSyl"), p = params();
    var sid = parseInt(p.get("sid"), 10), want = parseInt(p.get("id"), 10);
    function missing() {
      root.innerHTML = "";
      root.appendChild($("#cxSylMissing").content.cloneNode(true));
    }
    function sec(id, title, body) {
      return "<section class=\"cx-sec\" aria-labelledby=\"" + id + "\"><h2 class=\"cx-h2\" id=\"" + id + "\">" + esc(title) + "</h2>" + body + "</section>";
    }
    if (!(sid > 0)) return missing();
    root.innerHTML = "<p class=\"cx-loading\">Loading the syllabus…</p>";
    getJSON(DATA + "syl/b" + (sid % 256) + ".json").then(function (bucket) {
      var s = bucket[sid];
      if (!s || !s.in || !s.in.length) return missing();
      var entry = s.in.filter(function (x) { return x[0] === want; })[0] || s.in[0];
      return Promise.all([getJSON(DATA + "p/" + entry[0] + ".json"), getJSON(DATA + "programmes.json")]).then(function (r) {
        draw(s, entry, r[0], r[1]);
      });
    }).catch(missing);

    function draw(s, entry, prog, all) {
      var byId = {};
      all.forEach(function (x) { byId[x[0]] = x; });
      var page = "/Academic/Curriculum/" + prog.slug + "/";
      var sem = entry[1];
      var where = (sem ? "Semester " + sem + " of " : "Course list of ") + prog.name + ", " + prog.level;
      var mods = s.modules || [];
      var timed = mods.length > 0 && mods.every(function (m) { return m.hours; });
      var hours = timed ? mods.reduce(function (a, m) { return a + m.hours; }, 0) : 0;
      var maxH = timed ? Math.max.apply(null, mods.map(function (m) { return m.hours; })) : 0;
      var ids = [];
      s.in.forEach(function (x) { if (ids.indexOf(x[0]) < 0) ids.push(x[0]); });

      var tile = function (n, l, k) {
        return "<div class=\"cx-num cx-num--" + k + "\"><span class=\"cx-num-n\">" + esc(n) + "</span><span class=\"cx-num-l\">" + l + "</span></div>";
      };
      var h = "<section class=\"cx-band\" aria-label=\"Course at a glance\"><div class=\"cx-main\"><p class=\"cx-eb\">" + esc(s.code) +
        (s.nature ? " · " + esc(s.nature) : "") + "</p><h2 class=\"cx-name\">" + esc(s.name) + "</h2><p class=\"cx-sub\">" + esc(where) +
        "</p><div class=\"cx-acts\">" + (s.found ? "<button class=\"cx-btn cx-btn--solid\" type=\"button\" data-cx-print hidden>Print syllabus</button>" : "") +
        "<a class=\"cx-btn\" href=\"" + page + (sem ? "#sem-" + sem : "") + "\">Programme</a></div></div>" +
        tile(s.credits || "–", "Credits", "k") + (timed ? tile(hours, "Hours", "2") : "") +
        tile(s.ltp || "–", "L-T-P", timed ? "w" : "2") +
        tile(ids.length, ids.length === 1 ? "Programme teaches it" : "Programmes teach it", timed ? "p" : "w") + "</section>";

      if (!s.found) {
        h += "<div class=\"cx-empty cx-sec\"><p>No syllabus has been published for this course yet. The official site shows “Course Syllabus Not Found”.</p>" +
          "<p><a class=\"cx-btn cx-btn--solid\" href=\"" + page + "\">Back to programme</a></p></div>";
      } else if (mods.length) {
        h += sec("cxModH", "Modules", "<ol class=\"cx-mods\">" + mods.map(function (m) {
          return "<li><div class=\"cx-mod-h\">Module<b>" + esc(m.n) + "</b>" + (m.hours ? esc(m.hours) + " hours" +
            (timed ? "<div class=\"cx-bar\" aria-hidden=\"true\"><i style=\"width:" + Math.round(100 * m.hours / maxH) + "%\"></i></div>" : "") : "") +
            "</div><div class=\"cx-mod-t\">" + (m.title ? "<strong>" + esc(m.title) + "</strong>" : "") + "<p>" + esc(m.text) + "</p></div></li>";
        }).join("") + "</ol>");
      } else if (s.raw_syllabus) {
        h += sec("cxModH", "Syllabus", "<div class=\"cx-raw\">" + esc(s.raw_syllabus) + "</div>");
      }
      if (s.objectives && s.objectives.length) {
        h += sec("cxObjH", "Course objectives", "<ul>" + s.objectives.map(function (o) { return "<li>" + esc(o) + "</li>"; }).join("") + "</ul>");
      }
      if (s.outcomes && s.outcomes.length) {
        h += sec("cxCoH", "Course outcomes", "<div class=\"cx-cos\">" + s.outcomes.map(function (o) {
          var m = /^\s*(CO\s*\d+)\s*[:.\-–]\s*/i.exec(o);
          return "<p class=\"cx-co\">" + (m ? "<b>" + esc(m[1]) + "</b> " + esc(o.slice(m[0].length)) : esc(o)) + "</p>";
        }).join("") + "</div>");
      }
      [["essential", "Essential reading"], ["supplementary", "Supplementary reading"], ["journals", "Journals and other reading"]].forEach(function (k, i) {
        var l = s[k[0]];
        if (l && l.length) h += sec("cxRead" + i, k[1], "<ol class=\"cx-read\">" + l.map(function (b) { return "<li>" + esc(b) + "</li>"; }).join("") + "</ol>");
      });

      // one link per programme, to its semester when it has one, else to its course lists
      var also = [];
      s.in.forEach(function (x) {
        if (!byId[x[0]]) return;
        var at = -1;
        also.forEach(function (a, k) { if (a[0] === x[0]) at = k; });
        if (at < 0) also.push(x);
        else if (!also[at][1] && x[1]) also[at] = x;
      });
      if (also.length) {
        h += sec("cxAlsoH", "Taught in", "<ul class=\"cx-tiles\">" + also.map(function (x) {
          var q = byId[x[0]];
          return "<li><a href=\"/Academic/Curriculum/" + q[1] + "/" + (x[1] ? "#sem-" + x[1] : "#cxListH") + "\"><span class=\"cx-pl-l\">" +
            (x[1] ? "Semester " + x[1] : "Course list") + "</span><span class=\"cx-pl-n\">" + esc(q[2]) + "</span><span class=\"cx-pl-d\">" +
            esc(levelLabel(q[3])) + "</span></a></li>";
        }).join("") + "</ul>");
      }

      if (sem) {
        var row = (prog.sems.filter(function (x) { return x[0] === sem; })[0] || [0, []])[1];
        var i = -1;
        row.forEach(function (c, k) { if (c[0] === s.sid) i = k; });
        var pn = function (c, cls, label) {
          return "<a class=\"" + cls + "\" href=\"/Academic/Syllabus/?id=" + prog.id + "&amp;sid=" + c[0] + "\"><span class=\"cx-pl-l\">" + label +
            "</span><span class=\"cx-pl-n\">" + esc(c[1]) + " " + esc(c[2]) + "</span></a>";
        };
        if (i >= 0 && row.length > 1) {
          h += "<nav class=\"cx-pn\" aria-label=\"Other courses in semester " + sem + "\">" +
            (i > 0 ? pn(row[i - 1], "cx-pn-prev", "Previous course") : "") +
            (i < row.length - 1 ? pn(row[i + 1], "cx-pn-next", "Next course") : "") + "</nav>";
        }
      }
      root.innerHTML = h;
      printButton();
      reveal(root);

      var title = s.code + ": " + s.name;
      document.title = title + " | NIT Rourkela";
      var h1 = $("#ipTitle");
      if (h1) h1.textContent = title;
      var lede = $(".ip-hero .ip-lede");
      if (lede) lede.textContent = s.found ? "Modules, hours, outcomes and reading for the course." : "No syllabus has been published for this course yet.";
      var meta = $("meta[name='description']");
      if (meta) meta.setAttribute("content", "Syllabus of " + title + " (" + where + ") at NIT Rourkela.");
      var cur = $(".ip-crumbs [aria-current='page']");
      if (cur) cur.outerHTML = "<li><a href=\"" + page + "\">" + esc(prog.name + ", " + prog.level) + "</a></li><li aria-current=\"page\">" + esc(s.code) + "</li>";
    }
  }

  // Scholarships and Academic Forms: the search box hides what does not match, as you type
  function finder() {
    $$("[data-cx-find]").forEach(function (inp) {
      var items = $$(inp.getAttribute("data-cx-find"));
      var count = $(inp.getAttribute("data-cx-count")), none = $(inp.getAttribute("data-cx-none"));
      var noun = (inp.getAttribute("data-cx-noun") || "item|items").split("|");
      items.forEach(function (el) { el._q = (el.getAttribute("data-q") || el.textContent).toLowerCase(); el._w = words(el._q); });
      function run() {
        var ws = words(inp.value), n = 0;
        items.forEach(function (el) {
          var ok = ws.every(function (w) { return wordHits(w, el._q, el._w); });
          el.hidden = !ok;
          if (ok) n++;
        });
        if (count) count.textContent = ws.length ? n + " of " + items.length + " " + noun[1] : items.length + " " + noun[1];
        if (none) none.hidden = n > 0;
      }
      inp.addEventListener("input", run);
      if (inp.value) run();
    });
  }

  // Holidays: mark the ones that have gone by and name the next one
  function holidays() {
    var rows = $$("tr[data-date]"), box = $("#cxNext");
    if (!rows.length) return;
    var d = new Date(), pad = function (n) { return (n < 10 ? "0" : "") + n; };
    var today = d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()), next = null;
    rows.forEach(function (tr) {
      var end = tr.getAttribute("data-end") || tr.getAttribute("data-date");
      if (end < today) tr.classList.add("cx-past");
      else if (!next) next = tr;
    });
    if (!next || !box) return;
    next.classList.add("cx-nexttr");
    var td = next.children, start = next.getAttribute("data-date");
    var days = Math.round((Date.parse(start) - Date.parse(today)) / 864e5);
    var when = days <= 0 ? "today" : days === 1 ? "tomorrow" : "in " + days + " days";
    box.innerHTML = '<span class="cx-next-k">Next holiday</span> <b>' + esc(td[1].textContent) + "</b> <span>" +
      esc(td[2].textContent) + ", " + esc(td[3].textContent) + " (" + when + ")</span>";
    box.hidden = false;
  }

  /* Health Centre: times are taken in India Standard Time whatever the visitor's own time zone */
  function ist() {
    var d = new Date();
    return new Date(d.getTime() + (330 + d.getTimezoneOffset()) * 6e4);
  }
  function hm(s) { var p = s.split(":"); return +p[0] * 60 + +p[1]; }
  function clock(m) {
    var h = Math.floor(m / 60), mm = m % 60, pad = mm < 10 ? "0" : "";
    if (h === 12 && mm === 0) return "12:00 Noon";
    return (h % 12 || 12) + ":" + pad + mm + (h < 12 ? " AM" : " PM");
  }
  function opdNow() {
    var box = $("#hcOpen");
    if (!box) return;
    var now = ist(), pad = function (n) { return (n < 10 ? "0" : "") + n; };
    var iso = function (d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); };
    var hol = (box.getAttribute("data-holidays") || "").split(" ");
    var kindOf = function (d) { return d.getDay() === 0 || hol.indexOf(iso(d)) >= 0 ? "holiday" : "week"; };
    var span = function (k) { return box.getAttribute("data-" + k).split("-").map(hm); };
    var k = kindOf(now), r = span(k), m = now.getHours() * 60 + now.getMinutes(), msg;
    if (m >= r[0] && m < r[1]) {
      box.classList.add("hc-open--on");
      msg = "<b>Open now</b> <span>until " + clock(r[1]) + " today" + (k === "holiday" ? " (Sunday and holiday hours)" : "") + "</span>";
    } else {
      var day = now, when = "today";
      if (m >= r[0]) { day = new Date(now.getTime() + 864e5); when = "tomorrow"; }
      var r2 = span(kindOf(day));
      msg = "<b>Closed now</b> <span>opens at " + clock(r2[0]) + " " + when + "</span>";
    }
    box.innerHTML = msg + ' <span class="hc-open-z">India time</span>';
    box.hidden = false;
    $$(".hc-hrs").forEach(function (li) {
      if (li.getAttribute("data-k") === k) {
        li.classList.add("hc-hrs--today");
        li.insertAdjacentHTML("afterbegin", '<span class="hc-tag">Today</span>');
      }
    });
  }
  function specialistToday() {
    var li = $('.hc-day[data-day="' + ist().getDay() + '"]');
    if (!li) return;
    li.classList.add("hc-day--today");
    li.insertAdjacentHTML("afterbegin", '<span class="hc-tag">Today</span>');
  }

  /* Telephone Exchange: type an extension, get the number to dial from outside (rules read from the official text) */
  function dialler() {
    var form = $("#teDial");
    if (!form) return;
    var input = $("#teExt", form), out = $("#teOut", form);
    var direct = form.getAttribute("data-direct"), din = form.getAttribute("data-in"), dout = form.getAttribute("data-out");
    function link(n) { return '<a href="tel:' + n.replace(/[^+\d]/g, "").replace(/^0/, "+91") + '">' + n + "</a>"; }
    function show() {
      var v = input.value.replace(/\D/g, "").slice(0, 4);
      if (v !== input.value) input.value = v;
      if (!v) { out.textContent = ""; return; }
      if (v.length < 4) { out.textContent = "Type all four digits."; return; }
      if (direct.indexOf(v.charAt(0)) < 0) {
        out.textContent = "Extensions that start with " + v.charAt(0) + " can’t be dialled directly from outside the Institute.";
        return;
      }
      out.innerHTML = "From India: " + link(din + v) + "<br>From overseas: " + link(dout + v);
    }
    input.addEventListener("input", show);
    form.addEventListener("submit", function (e) { e.preventDefault(); show(); });
    form.hidden = false;
  }

  /* Departments: placement year buttons show one year's table */
  function placementYears() {
    $$("[data-dp-years]").forEach(function (box) {
      var btns = $$("button.dp-yb", box);
      btns.forEach(function (b) {
        b.addEventListener("click", function () {
          btns.forEach(function (o) {
            var on = o === b;
            o.setAttribute("aria-pressed", on ? "true" : "false");
            var panel = document.getElementById(o.getAttribute("aria-controls"));
            if (panel) panel.hidden = !on;
          });
        });
      });
      /* CDC: an official /CDC/PlacementStatistics/?id=2023-24 link opens on that year */
      var key = box.getAttribute("data-dp-query");
      if (key && location.search.length > 1) {
        var want = new URLSearchParams(location.search.replace(/amp;/g, "")).get(key);
        btns.forEach(function (b) { if (want && b.getAttribute("data-year") === want) b.click(); });
      }
    });
  }

  /* Departments: an official /XX/Curriculum/?id= or /XX/Syllabus/?id=&sid= link opens our page for that programme */
  function deptForward() {
    var box = $("#dpFwd");
    if (!box || location.search.length < 2) return;
    var q = new URLSearchParams(location.search.replace(/amp;/g, "")), id = q.get("id"), sid = q.get("sid");
    var map = {};
    try { map = JSON.parse(box.getAttribute("data-map") || "{}"); } catch (e) { return; }
    if (box.getAttribute("data-kind") === "syllabus" && /^\d+$/.test(id || "") && /^\d+$/.test(sid || "")) {
      location.replace("/Academic/Syllabus/?id=" + id + "&sid=" + sid);
    } else if (id && map[id]) {
      location.replace(map[id]);
    }
  }

  finder();
  placementYears();
  deptForward();
  holidays();
  opdNow();
  specialistToday();
  dialler();
  if ($("#cxList")) hub();
  else if ($("#cxSyl")) syllabus();
  else if ($(".cx-band")) programme();
  reveal(document);
  if (!$("#cxSyl")) countUp(document);
})();
