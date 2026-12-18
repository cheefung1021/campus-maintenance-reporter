// Small page helpers. Every form still works without this file; it only adds feedback.
// - focuses the first field with an error
// - shows the chosen photo's name and a drag state on the drop zone
// - live character count on the description
// - busy state on submit ("Sending…"), so a slow upload is not sent twice
// - warns before leaving the report form with unsent changes
// - "Copy Link" on the confirmation page, announced to screen readers
// - motion: reveal-on-scroll, nav shadow, dashboard count-up (all skipped with prefers-reduced-motion)
document.addEventListener('DOMContentLoaded', function () {
  var live = document.getElementById('live');
  var announce = function (text) {
    if (!live) return;
    live.textContent = '';
    window.setTimeout(function () { live.textContent = text; }, 50);
  };

  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Reveal sections as they scroll into view (CSS does the animation; see "motion" in style.css).
  var reveals = document.querySelectorAll('[data-reveal]');
  if (reduceMotion || !('IntersectionObserver' in window)) {
    reveals.forEach(function (el) { el.classList.add('is-in'); });
  } else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { entry.target.classList.add('is-in'); io.unobserve(entry.target); }
      });
    }, { rootMargin: '0px 0px -10% 0px', threshold: 0.12 });
    reveals.forEach(function (el) { io.observe(el); });
  }

  // Nav shadow once the page has scrolled.
  var nav = document.querySelector('.nav');
  if (nav) {
    var onScroll = function () { nav.classList.toggle('is-scrolled', window.scrollY > 4); };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  // Dashboard counts tick up from 0 in under a second. The real number is in the HTML, so no-JS users get it at once.
  if (!reduceMotion) {
    document.querySelectorAll('[data-count]').forEach(function (el) {
      var target = parseInt(el.textContent, 10);
      if (!(target > 0)) return;
      var start = null, duration = 700;
      var tick = function (t) {
        if (start === null) start = t;
        var p = Math.min(1, (t - start) / duration);
        el.textContent = String(Math.round(target * (1 - Math.pow(1 - p, 3))));
        if (p < 1) window.requestAnimationFrame(tick);
      };
      el.textContent = '0';
      window.setTimeout(function () { window.requestAnimationFrame(tick); }, 250);
    });
  }

  var firstInvalid = document.querySelector('[aria-invalid="true"]');
  if (firstInvalid) {
    var target = firstInvalid.matches('fieldset') ? firstInvalid.querySelector('input') : firstInvalid;
    if (target) target.focus();
  }

  var drop = document.querySelector('.drop');
  if (drop) {
    var input = drop.querySelector('input[type="file"]');
    var label = drop.querySelector('[data-file-label]');
    var original = label.textContent;
    var show = function () {
      var file = input.files && input.files[0];
      label.textContent = file ? file.name : original;
      drop.classList.toggle('has-file', !!file);
      if (file) announce('Photo chosen: ' + file.name);
    };
    input.addEventListener('change', show);
    ['dragenter', 'dragover'].forEach(function (t) { drop.addEventListener(t, function () { drop.classList.add('is-dragging'); }); });
    ['dragleave', 'drop'].forEach(function (t) { drop.addEventListener(t, function () { drop.classList.remove('is-dragging'); }); });
    if (input.files && input.files[0]) show();
  }

  document.querySelectorAll('[data-counter]').forEach(function (area) {
    var out = document.getElementById(area.getAttribute('data-counter'));
    var max = area.getAttribute('maxlength');
    var update = function () {
      out.textContent = area.value.length + ' / ' + max;
      out.classList.toggle('is-near', area.value.length > max * 0.9);
    };
    area.addEventListener('input', update);
    update();
  });

  // The button stays enabled until the request actually starts, then shows a spinner.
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

  var copy = document.querySelector('[data-copy]');
  if (copy) {
    var copyLabel = copy.querySelector('[data-copy-label]') || copy;
    copy.addEventListener('click', function () {
      var field = document.getElementById(copy.getAttribute('data-copy'));
      var done = function () {
        copyLabel.textContent = 'Link Copied';
        copy.classList.add('is-done');
        announce('Tracking link copied to the clipboard.');
      };
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(field.value).then(done, function () { field.select(); });
      } else {
        field.select(); document.execCommand('copy'); done();
      }
    });
  }
});
