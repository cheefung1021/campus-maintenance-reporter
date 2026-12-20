// Page behaviour for the "Field Desk" design. Every form and link works without this file; it adds feedback and motion.
//  0. Language: words set from script come from #i18n; the menu closes on Escape or an outside click
//  1. Theme toggle (light/dark, saved) and the "Pause Animations" switch (saved; stops every loop and autoplay)
//  2. Local dates with Intl.DateTimeFormat, counts with Intl.NumberFormat
//  3. Motion: reveal on scroll, chapter rail, hero preview notices, stage tabs (keyboard + URL hash)
//  4. Forms: focus the first error, photo drop zone, character count, step rail, busy submit, unsaved-changes warning
//  5. "Copy Link" on the confirmation page
// Motion only starts when the user has not asked for reduced motion. No layout reads (no getBoundingClientRect).
document.addEventListener('DOMContentLoaded', function () {
  var doc = document.documentElement;
  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var live = document.getElementById('live');
  var announce = function (text) {
    if (!live) return;
    live.textContent = '';
    window.setTimeout(function () { live.textContent = text; }, 50);
  };
  // Words set from script, in the page's language (sent by the server as JSON in #i18n).
  var strings = {};
  try { strings = JSON.parse(document.getElementById('i18n').textContent); } catch (e) { /* English */ }
  var L = function (key, values) {
    var s = strings[key] || key;
    Object.keys(values || {}).forEach(function (k) { s = s.replace('{' + k + '}', values[k]); });
    return s;
  };
  var locale = { en: 'en-MY', 'zh-Hans': 'zh-Hans-MY', ms: 'ms-MY' }[doc.lang] || 'en-MY';
  var save = function (key, value) { try { localStorage.setItem(key, value); } catch (e) { /* private mode */ } };

  /* ---------- 1. theme ---------- */
  var themeMeta = document.getElementById('theme-color');
  var setThemeLabels = function () {
    var dark = doc.getAttribute('data-theme') === 'dark';
    document.querySelectorAll('[data-theme-toggle]').forEach(function (b) {
      b.setAttribute('aria-label', dark ? L('Switch to Light Theme') : L('Switch to Dark Theme'));
    });
    if (themeMeta) themeMeta.setAttribute('content', dark ? '#0a1420' : '#f4f9fc');
  };
  document.querySelectorAll('[data-theme-toggle]').forEach(function (b) {
    b.addEventListener('click', function () {
      var next = doc.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      doc.setAttribute('data-theme', next);
      save('theme', next);
      setThemeLabels();
      announce(next === 'dark' ? L('Dark theme on.') : L('Light theme on.'));
    });
  });
  setThemeLabels();

  /* ---------- 1b. pause animations ---------- */
  var paused = function () { return reduceMotion || doc.classList.contains('is-paused'); };
  var motionListeners = [];
  var setMotionLabels = function () {
    var on = doc.classList.contains('is-paused');
    document.querySelectorAll('[data-motion-toggle]').forEach(function (b) {
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      var l = b.querySelector('[data-motion-label]');
      if (l) l.textContent = on ? L('Play Animations') : L('Pause Animations');
    });
  };
  document.querySelectorAll('[data-motion-toggle]').forEach(function (b) {
    b.addEventListener('click', function () {
      var on = !doc.classList.contains('is-paused');
      doc.classList.toggle('is-paused', on);
      save('motion', on ? 'paused' : 'playing');
      setMotionLabels();
      motionListeners.forEach(function (fn) { fn(); });
      announce(on ? L('Animations paused.') : L('Animations playing.'));
    });
  });
  setMotionLabels();

  /* language menu: close on Escape or a click outside */
  document.querySelectorAll('[data-lang]').forEach(function (menu) {
    document.addEventListener('click', function (e) { if (menu.open && !menu.contains(e.target)) menu.open = false; });
    menu.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && menu.open) { menu.open = false; menu.querySelector('summary').focus(); }
    });
  });

  /* ---------- 2. dates and numbers in the reader's format ---------- */
  if (window.Intl && Intl.DateTimeFormat) {
    var dateFmt = new Intl.DateTimeFormat(locale, {
      day: 'numeric', month: 'short', year: 'numeric', hour: 'numeric', minute: '2-digit', timeZone: 'Asia/Kuala_Lumpur'
    });
    document.querySelectorAll('time[data-local]').forEach(function (t) {
      var d = new Date(t.getAttribute('datetime'));
      if (!isNaN(d)) t.textContent = dateFmt.format(d);
    });
  }
  var numFmt = window.Intl ? new Intl.NumberFormat(locale) : null;
  document.querySelectorAll('[data-count]').forEach(function (el) {
    var target = parseInt(el.textContent, 10);
    if (!(target > 0) || !numFmt) return;
    if (reduceMotion) { el.textContent = numFmt.format(target); return; }
    var start = null, duration = 800;
    var tick = function (t) {
      if (start === null) start = t;
      var p = Math.min(1, (t - start) / duration);
      el.textContent = numFmt.format(Math.round(target * (1 - Math.pow(1 - p, 3))));
      if (p < 1) window.requestAnimationFrame(tick);
    };
    el.textContent = numFmt.format(0);
    window.setTimeout(function () { window.requestAnimationFrame(tick); }, 250);
  });

  /* ---------- 3. reveal on scroll ---------- */
  var reveals = document.querySelectorAll('[data-reveal]');
  if (reduceMotion || !('IntersectionObserver' in window)) {
    reveals.forEach(function (el) { el.classList.add('is-in'); });
  } else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { entry.target.classList.add('is-in'); io.unobserve(entry.target); }
      });
    }, { rootMargin: '0px 0px -10% 0px', threshold: 0.1 });
    reveals.forEach(function (el) { io.observe(el); });
  }

  /* chapter rail: mark the section in view */
  var railLinks = document.querySelectorAll('[data-rail]');
  if (railLinks.length && 'IntersectionObserver' in window) {
    var setCurrent = function (id) {
      railLinks.forEach(function (a) { a.setAttribute('aria-current', a.getAttribute('data-rail') === id ? 'true' : 'false'); });
    };
    var chapterIO = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) setCurrent(e.target.id); });
    }, { rootMargin: '-45% 0px -50% 0px' });
    document.querySelectorAll('[data-chapter]').forEach(function (s) { chapterIO.observe(s); });
    setCurrent('top');
  }

  /* hero preview: a notice swaps every few seconds (example data). Stops when paused or reduced. */
  var toast = document.querySelector('[data-toast]');
  var toastItems = document.querySelectorAll('[data-toast-items] li');
  if (toast && toastItems.length) {
    var ti = 0, toastTimer = null;
    var title = toast.querySelector('[data-toast-title]');
    var body = toast.querySelector('[data-toast-body]');
    var time = toast.querySelector('[data-toast-time]');
    var nextToast = function () {
      toast.classList.remove('is-in');
      toast.classList.add('is-out');
      window.setTimeout(function () {
        ti = (ti + 1) % toastItems.length;
        var it = toastItems[ti];
        title.textContent = it.getAttribute('data-title');
        body.textContent = it.getAttribute('data-body');
        time.textContent = it.getAttribute('data-time');
        toast.classList.remove('is-out');
        window.requestAnimationFrame(function () { toast.classList.add('is-in'); });
      }, 220);
    };
    var runToast = function () {
      window.clearInterval(toastTimer);
      if (!paused() && !document.hidden) toastTimer = window.setInterval(nextToast, 3600);
    };
    motionListeners.push(runToast);
    document.addEventListener('visibilitychange', runToast);
    runToast();
  }

  /* stage tabs: arrow keys, Home/End, URL hash on user choice, autoplay until the user takes over */
  var stages = document.querySelector('[data-stages]');
  if (stages) {
    var tabs = Array.prototype.slice.call(stages.querySelectorAll('[role="tab"]'));
    var panels = tabs.map(function (t) { return document.getElementById(t.getAttribute('aria-controls')); });
    var stageMs = 5000, auto = !reduceMotion, autoTimer = null, current = 0;
    stages.style.setProperty('--stage-ms', stageMs + 'ms');
    var select = function (i, opts) {
      opts = opts || {};
      current = (i + tabs.length) % tabs.length;
      tabs.forEach(function (t, j) {
        var on = j === current;
        t.setAttribute('aria-selected', on ? 'true' : 'false');
        t.tabIndex = on ? 0 : -1;
        panels[j].hidden = !on;
      });
      if (opts.focus) tabs[current].focus();
      if (opts.user) {
        auto = false;
        stages.classList.remove('is-auto');
        window.clearTimeout(autoTimer);
        if (history.replaceState) history.replaceState(null, '', '#how-' + tabs[current].getAttribute('data-stage'));
      }
    };
    var schedule = function () {
      window.clearTimeout(autoTimer);
      var on = auto && !paused() && !document.hidden;
      stages.classList.toggle('is-auto', on);
      if (on) autoTimer = window.setTimeout(function () {
        select(current + 1); // the newly selected tab's own bar starts its run
        schedule();
      }, stageMs);
    };
    tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { select(i, { user: true }); });
      t.addEventListener('keydown', function (e) {
        var k = e.key, to = null;
        if (k === 'ArrowRight' || k === 'ArrowDown') to = current + 1;
        else if (k === 'ArrowLeft' || k === 'ArrowUp') to = current - 1;
        else if (k === 'Home') to = 0;
        else if (k === 'End') to = tabs.length - 1;
        if (to !== null) { e.preventDefault(); select(to, { focus: true, user: true }); }
      });
    });
    var fromHash = tabs.findIndex(function (t) { return location.hash === '#how-' + t.getAttribute('data-stage'); });
    if (fromHash >= 0) { select(fromHash, { user: true }); stages.scrollIntoView(); }
    else select(0);
    // only start autoplay once the strip is on screen
    if ('IntersectionObserver' in window) {
      var seen = false;
      new IntersectionObserver(function (entries, obs) {
        if (entries[0].isIntersecting && !seen) { seen = true; schedule(); obs.disconnect(); }
      }, { threshold: 0.4 }).observe(stages);
    }
    motionListeners.push(schedule);
    document.addEventListener('visibilitychange', schedule);
  }

  /* ---------- 4. forms ---------- */
  var firstInvalid = document.querySelector('[aria-invalid="true"]');
  if (firstInvalid) {
    var target = firstInvalid.matches('fieldset') ? firstInvalid.querySelector('input') : firstInvalid;
    if (target) target.focus();
  }

  var drop = document.querySelector('.drop');
  if (drop) {
    var fileInput = drop.querySelector('input[type="file"]');
    var fileLabel = drop.querySelector('[data-file-label]');
    var original = fileLabel.textContent;
    var showFile = function () {
      var file = fileInput.files && fileInput.files[0];
      fileLabel.textContent = file ? file.name : original;
      drop.classList.toggle('has-file', !!file);
      if (file) announce(L('Photo chosen: {name}', { name: file.name }));
    };
    fileInput.addEventListener('change', showFile);
    ['dragenter', 'dragover'].forEach(function (t) { drop.addEventListener(t, function () { drop.classList.add('is-dragging'); }); });
    ['dragleave', 'drop'].forEach(function (t) { drop.addEventListener(t, function () { drop.classList.remove('is-dragging'); }); });
    if (fileInput.files && fileInput.files[0]) showFile();
  }

  document.querySelectorAll('[data-counter]').forEach(function (area) {
    var out = document.getElementById(area.getAttribute('data-counter'));
    var max = parseInt(area.getAttribute('maxlength'), 10);
    var update = function () {
      out.textContent = area.value.length + ' / ' + max;
      out.classList.toggle('is-near', area.value.length > max * 0.9);
    };
    area.addEventListener('input', update);
    update();
  });

  // step rail beside the report form: the step you are on, and the ones you have filled in
  var steps = document.querySelector('[data-steps]');
  var reportForm = document.getElementById('report');
  if (steps && reportForm) {
    var stepItems = steps.querySelectorAll('[data-step]');
    var filled = {
      location: function () { return reportForm.elements.location.value.trim() !== ''; },
      category: function () { return !!reportForm.querySelector('input[name="category"]:checked'); },
      description: function () { return reportForm.elements.description.value.trim() !== ''; },
      photo: function () { var f = reportForm.elements.photo; return !!(f.files && f.files[0]); }
    };
    var refresh = function () {
      var active = document.activeElement && document.activeElement.closest ? document.activeElement.closest('[data-field]') : null;
      stepItems.forEach(function (li) {
        var key = li.getAttribute('data-step');
        li.classList.toggle('is-done', filled[key]());
        li.classList.toggle('is-active', !!active && active.getAttribute('data-field') === key);
      });
    };
    ['input', 'change', 'focusin', 'focusout'].forEach(function (t) { reportForm.addEventListener(t, function () { window.setTimeout(refresh, 0); }); });
    refresh();
  }

  // The button stays enabled until the request actually starts, then shows a spinner and "…" label.
  document.querySelectorAll('form[data-busy-label]').forEach(function (form) {
    form.addEventListener('submit', function () {
      var btn = form.querySelector('button[type="submit"]');
      if (!btn) return;
      var text = btn.querySelector('[data-btn-label]');
      if (text) text.textContent = form.getAttribute('data-busy-label');
      btn.classList.add('is-busy');
      btn.setAttribute('aria-busy', 'true');
      window.setTimeout(function () { btn.disabled = true; }, 0);
    });
  });

  // Warn before leaving the report form with unsent changes.
  var guarded = document.querySelector('form[data-guard]');
  if (guarded) {
    var dirty = false;
    guarded.addEventListener('input', function () { dirty = true; });
    guarded.addEventListener('change', function () { dirty = true; });
    guarded.addEventListener('submit', function () { dirty = false; });
    window.addEventListener('beforeunload', function (e) {
      if (!dirty) return;
      e.preventDefault();
      e.returnValue = '';
    });
  }

  /* ---------- 5. copy link ---------- */
  var copy = document.querySelector('[data-copy]');
  if (copy) {
    var copyLabel = copy.querySelector('[data-copy-label]') || copy;
    copy.addEventListener('click', function () {
      var field = document.getElementById(copy.getAttribute('data-copy'));
      var done = function () {
        copyLabel.textContent = L('Link Copied');
        copy.classList.add('is-done');
        announce(L('Tracking link copied to the clipboard.'));
        window.setTimeout(function () { copyLabel.textContent = L('Copy Link'); copy.classList.remove('is-done'); }, 2500);
      };
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(field.value).then(done, function () { field.select(); });
      } else {
        field.select(); document.execCommand('copy'); done();
      }
    });
  }
});
