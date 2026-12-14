// Moves focus to the first field with an error, shows the chosen photo's name, and makes "Copy link" work.
document.addEventListener('DOMContentLoaded', function () {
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
    };
    input.addEventListener('change', show);
    ['dragenter', 'dragover'].forEach(function (t) { drop.addEventListener(t, function () { drop.classList.add('is-dragging'); }); });
    ['dragleave', 'drop'].forEach(function (t) { drop.addEventListener(t, function () { drop.classList.remove('is-dragging'); }); });
    show();
  }

  document.querySelectorAll('[data-counter]').forEach(function (area) {
    var out = document.getElementById(area.getAttribute('data-counter'));
    var max = area.getAttribute('maxlength');
    var update = function () { out.textContent = area.value.length + ' / ' + max; };
    area.addEventListener('input', update);
    update();
  });

  var copy = document.querySelector('[data-copy]');
  if (copy) {
    copy.addEventListener('click', function () {
      var field = document.getElementById(copy.getAttribute('data-copy'));
      var done = function () { copy.textContent = 'Link copied'; };
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(field.value).then(done);
      } else {
        field.select(); document.execCommand('copy'); done();
      }
    });
  }
});
