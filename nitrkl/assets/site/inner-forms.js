/* NIT Rourkela: online forms on redesigned inner pages (Apply Transcript, Transcript Status).
   Checks each box when the reader leaves it and again on submit, with the message right under the
   box and a list of every error at the top that links to each box (GIGW 3.0, WCAG 3.3.1 to 3.3.3).
   Apply Transcript also adds up the certificates into the total to be paid, and marks each numbered
   section complete as it is filled in.

   Sending: a form is posted to the address in its data-endpoint. Until the Institute's application
   system is connected there is no endpoint, and a complete form shows where to apply instead
   (data-official). Without this script the browser's own checks apply. */
(function () {
  'use strict';
  var doc = document;
  var forms = [].slice.call(doc.querySelectorAll('form.ix-form'));
  if (!forms.length) return;

  var THIS_YEAR = new Date().getFullYear();
  var inr = function (n) { return '₹' + Number(n).toLocaleString('en-IN'); };
  var labelOf = function (el) { return el.getAttribute('data-label') || el.name; };

  // ---------- Fees ----------
  // Transcripts: Rs 1000 for the set of 2 and Rs 500 for each additional one (official Transcript page).
  // Other certificates: the fee is not published; their rows carry data-fee="" until it is known.
  function feeFor(row, qty) {
    var rule = row.getAttribute('data-fee');
    if (!qty) return 0;
    if (rule === 'transcript') return 1000 + Math.max(0, qty - 2) * 500;
    if (rule && !isNaN(+rule)) return +rule * qty;
    return null; // not known
  }

  forms.forEach(function (form) {
    form.noValidate = true;
    var summary = doc.getElementById('formErrors');
    var notice = doc.getElementById('formNotice');
    var rows = [].slice.call(form.querySelectorAll('.ix-cert'));
    var totalOut = form.querySelector('#f-total');
    var totalNote = form.querySelector('#f-total-n');
    var touched = {};
    var total = { amount: 0, known: true };

    // ---------- Messages under the boxes ----------
    function errEl(el) {
      var id = el.id + '-err';
      var p = doc.getElementById(id);
      if (!p) {
        p = doc.createElement('p');
        p.className = 'ix-err';
        p.id = id;
        p.hidden = true;
        if (el.id === 'f-certs') el.insertAdjacentElement('afterend', p);
        else (el.closest('.ix-field') || el.closest('.ix-cert') || el.closest('.ix-fs')).appendChild(p);
        var d = el.getAttribute('aria-describedby');
        el.setAttribute('aria-describedby', d ? d + ' ' + id : id);
      }
      return p;
    }
    function show(el, msg) {
      var p = errEl(el);
      if (msg) { p.textContent = msg; p.hidden = false; el.setAttribute('aria-invalid', 'true'); }
      else { p.textContent = ''; p.hidden = true; el.removeAttribute('aria-invalid'); }
    }

    // ---------- Rules ----------
    function check(el) {
      var v = (el.value || '').trim();
      var name = labelOf(el);
      if (el.type === 'checkbox') return el.required && !el.checked ? 'Tick the declaration to confirm you have read the information' : '';
      if (el.type === 'file') {
        var f = el.files && el.files[0];
        if (!f) return el.required ? 'Choose the ' + name + ' file' : '';
        if (!/\.pdf$/i.test(f.name) && f.type !== 'application/pdf') return 'The ' + name + ' must be a PDF file';
        var max = +el.getAttribute('data-max');
        if (max && f.size > max) return 'The ' + name + ' file is ' + Math.ceil(f.size / 1024) + ' KB; it must be under ' + el.getAttribute('data-max-t');
        return '';
      }
      if (!v) return el.required ? (el.getAttribute('data-msg') || (el.tagName === 'SELECT' ? 'Select your ' + name : 'Enter your ' + name)) : '';
      if (el.type === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v)) return 'Enter an email ID in the format name@example.com';
      if (el.type === 'tel' && !/^[6-9]\d{9}$/.test(v)) return 'Enter a 10-digit mobile number';
      if (el.hasAttribute('data-year')) {
        if (!/^\d{4}$/.test(v) || +v < 1961 || +v > THIS_YEAR + 6) return 'Enter the ' + name + ' as a 4-digit year, for example 2019';
        var after = el.getAttribute('data-after') && doc.getElementById(el.getAttribute('data-after'));
        if (after && /^\d{4}$/.test(after.value.trim()) && +v < +after.value.trim()) return 'The Graduation Year cannot be before the Admission Year';
      }
      if (el.hasAttribute('data-past') && v > new Date().toISOString().slice(0, 10)) return 'The Transaction Date cannot be in the future';
      if (el.id === 'f-amt') {
        if (!(+v > 0)) return 'Enter the Amount Paid in rupees';
        if (total.known && total.amount > 0 && +v !== total.amount) return 'The Amount Paid (' + inr(+v) + ') does not match the total to be paid (' + inr(total.amount) + ')';
      }
      if (el.type === 'number' && el.closest('.ix-cert') && !el.disabled && !(+v >= 1)) return 'Enter how many you need, 1 or more';
      return '';
    }
    function checkCerts(silent) {
      var box = form.querySelector('#f-certs');
      if (!box) return '';
      var any = rows.some(function (r) { return r.querySelector('input[type="checkbox"]').checked; });
      var msg = any ? '' : 'Tick at least one certificate';
      if (!silent) show(box, msg);
      return msg;
    }

    // ---------- Certificates and the total ----------
    function recalc() {
      if (!rows.length) return;
      total.amount = 0; total.known = true;
      var unknown = [];
      rows.forEach(function (r) {
        var cb = r.querySelector('input[type="checkbox"]');
        var q = r.querySelector('input[type="number"]');
        var a = r.querySelector('.ix-cert-a input');
        var n = cb.checked ? Math.max(0, Math.floor(+q.value || 0)) : 0;
        var fee = feeFor(r, n);
        if (fee === null) { total.known = false; unknown.push(cb.parentNode.textContent.trim()); a.value = 'As per Institute'; }
        else { total.amount += fee; a.value = fee.toLocaleString('en-IN'); }
        r.classList.toggle('is-on', cb.checked);
      });
      totalOut.textContent = inr(total.amount) + (total.known ? '' : ' +');
      totalNote.textContent = total.known
        ? 'Transcripts: ₹1,000 for the set of 2 and ₹500 for each additional one.'
        : 'Plus the Institute’s fee for: ' + unknown.join(', ') + '. Check it with transcript[at]nitrkl.ac.in before you pay.';
      var amt = form.querySelector('#f-amt');
      if (amt && touched[amt.id]) show(amt, check(amt));
    }
    rows.forEach(function (r) {
      var cb = r.querySelector('input[type="checkbox"]');
      var q = r.querySelector('input[type="number"]');
      cb.addEventListener('change', function () {
        q.disabled = !cb.checked;
        if (cb.checked) { if (!(+q.value >= 1)) q.value = r.getAttribute('data-fee') === 'transcript' ? 2 : 1; }
        else { q.value = 0; show(q, ''); }
        if (touched['f-certs']) checkCerts();
        recalc(); progress();
      });
      q.addEventListener('input', function () { recalc(); if (touched[q.id]) show(q, check(q)); progress(); });
    });

    // ---------- Email verification (done by the Institute's system) ----------
    var vBtn = form.querySelector('#f-email-btn');
    if (vBtn) vBtn.addEventListener('click', function () {
      var em = form.querySelector('#f-email');
      touched[em.id] = true;
      var msg = check(em);
      show(em, msg);
      if (msg) { em.focus(); return; }
      var s = form.querySelector('#f-email-v');
      s.textContent = form.getAttribute('data-endpoint')
        ? 'A verification code has been sent to ' + em.value.trim()
        : 'Email Id not Verified: the code is sent by the Institute’s application system, which this page is not connected to yet';
    });

    // ---------- Sections marked complete as they are filled in ----------
    function progress() {
      [].forEach.call(form.querySelectorAll('.ix-fs'), function (fs) {
        var ok = [].every.call(fs.querySelectorAll('input, select, textarea'), function (el) {
          if (el.disabled || el.readOnly || el.type === 'button') return true;
          return !check(el);
        });
        if (fs.querySelector('#f-certs')) ok = ok && !checkCerts(true);
        var badge = fs.querySelector('.ix-fs-ok');
        if (badge) badge.hidden = !ok;
      });
    }

    // ---------- When the reader leaves a box, and as they correct it ----------
    form.addEventListener('focusout', function (e) {
      var el = e.target;
      if (!el.matches('input, select, textarea') || el.readOnly || el.type === 'button') return;
      if (el.type === 'checkbox' && el.name === 'cert') return;
      touched[el.id] = true;
      show(el, check(el));
      progress();
    });
    form.addEventListener('input', function (e) {
      var el = e.target;
      if (touched[el.id]) show(el, check(el));
      if (el.id === 'f-adm' && touched['f-grad']) { var g = form.querySelector('#f-grad'); show(g, check(g)); }
      if (el.id === 'f-email') { var s = form.querySelector('#f-email-v'); if (s) s.textContent = 'Email Id not Verified'; }
      progress();
    });
    form.addEventListener('change', function (e) {
      var el = e.target;
      if (el.type === 'file' || el.type === 'checkbox' || el.tagName === 'SELECT') { touched[el.id] = true; if (el.name !== 'cert') show(el, check(el)); }
      progress();
    });

    // ---------- Submit ----------
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var errors = [];
      // in the order of the page, so the list reads like the form
      [].forEach.call(form.querySelectorAll('input, select, textarea, #f-certs'), function (el) {
        if (el.id === 'f-certs') {
          touched['f-certs'] = true;
          var cm = checkCerts();
          if (cm) errors.push(['c-1', cm]);
          return;
        }
        if (el.disabled || el.readOnly || el.type === 'button' || (el.type === 'checkbox' && el.name === 'cert')) return;
        touched[el.id] = true;
        var msg = check(el);
        show(el, msg);
        if (msg) errors.push([el.id, msg]);
      });
      // the status look-up needs one of its two boxes
      var either = form.querySelectorAll('[data-either]');
      if (either.length) {
        var filled = [].some.call(either, function (el) { return el.value.trim(); });
        if (!filled) { show(either[0], 'Enter your Email Id or your Transcript Reference No.'); errors.unshift([either[0].id, 'Enter your Email Id or your Transcript Reference No.']); }
      }
      progress();

      if (notice) notice.hidden = true;
      if (errors.length) {
        summary.innerHTML = '<h2>There ' + (errors.length === 1 ? 'is 1 problem' : 'are ' + errors.length + ' problems') + ' with the form</h2><ul>' +
          errors.map(function (x) { return '<li><a href="#' + x[0] + '">' + x[1].replace(/&/g, '&amp;').replace(/</g, '&lt;') + '</a></li>'; }).join('') + '</ul>';
        summary.hidden = false;
        summary.focus();
        summary.scrollIntoView({ block: 'start' });
        return;
      }
      summary.hidden = true;
      var endpoint = form.getAttribute('data-endpoint');
      if (endpoint) { form.action = endpoint; form.submit(); return; }
      var official = form.getAttribute('data-official');
      notice.innerHTML = '<i class="bi bi-receipt" aria-hidden="true"></i><div>' +
        '<p><strong>Everything is filled in correctly.</strong> Applications are received by the Institute’s application system, which this page is not connected to yet, so nothing has been sent.</p>' +
        '<p>Please submit on the current form: <a href="' + official + '" target="_blank" rel="noopener">' + (form.getAttribute('data-official-t') || 'open the application form') + '<span class="visually-hidden"> (opens in a new tab)</span></a>.</p></div>';
      notice.hidden = false;
      notice.focus();
      notice.scrollIntoView({ block: 'start' });
    });

    // links in the error list move the focus to the box
    if (summary) summary.addEventListener('click', function (e) {
      var a = e.target.closest('a[href^="#"]');
      if (!a) return;
      var el = doc.getElementById(a.getAttribute('href').slice(1));
      if (!el) return;
      e.preventDefault();
      el.scrollIntoView({ block: 'center' });
      el.focus();
    });

    // Scrolling the page with the pointer over a focused number box would change its value
    // (a quantity or the amount paid) without the user noticing; scroll the page instead
    form.addEventListener('wheel', function (e) {
      if (e.target.type === 'number' && e.target === doc.activeElement) e.target.blur();
    }, { passive: true });

    // A long form: ask before leaving the page with details typed in and not sent
    var dirty = false;
    form.addEventListener('input', function () { dirty = true; });
    form.addEventListener('change', function () { dirty = true; });
    window.addEventListener('beforeunload', function (e) {
      if (!dirty || !form.querySelector('[data-label][required]')) return;
      e.preventDefault();
      e.returnValue = '';
    });
    form.addEventListener('submit', function () {
      if (form.getAttribute('data-endpoint') && !form.querySelector('[aria-invalid="true"]')) dirty = false;
    });

    recalc();
    progress();
  });
})();
