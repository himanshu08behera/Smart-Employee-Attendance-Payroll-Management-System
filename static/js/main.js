// ===== main.js : sidebar, live search, small helpers =====
document.addEventListener('DOMContentLoaded', function () {

  // 1) mark the active link in the sidebar and open its group
  var here = window.location.pathname;
  var best = null;
  document.querySelectorAll('.nav a').forEach(function (a) {
    var p = a.getAttribute('href');
    if (!p || p === '#') return;
    if (here === p || (p.length > 1 && here.indexOf(p) === 0)) {
      if (!best || p.length > best.getAttribute('href').length) best = a;
    }
  });
  if (best) {
    best.classList.add('active');
    var grp = best.closest('.nav-group');
    if (grp) grp.classList.add('open');
  }
  document.querySelectorAll('.nav-head').forEach(function (h) {
    h.addEventListener('click', function () { h.parentElement.classList.toggle('open'); });
  });

  // 2) mobile menu button
  var mb = document.getElementById('menuBtn');
  if (mb) mb.addEventListener('click', function () {
    document.getElementById('sidebar').classList.toggle('show');
  });

  // 3) live search : any form with data-live reloads the table while typing (uses fetch)
  document.querySelectorAll('form[data-live]').forEach(function (form) {
    var target = document.querySelector(form.dataset.live);
    var timer = null;
    function load() {
      var params = new URLSearchParams(new FormData(form));
      params.set('partial', '1');
      fetch(form.getAttribute('action') + '?' + params.toString(), {headers: {'X-Requested-With': 'fetch'}})
        .then(function (r) { return r.text(); })
        .then(function (html) {
          target.innerHTML = html;
          params.delete('partial');
          history.replaceState(null, '', form.getAttribute('action') + '?' + params.toString());
        });
    }
    form.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(load, 250); });
    form.addEventListener('change', load);
    form.addEventListener('submit', function (e) { e.preventDefault(); load(); });
  });

  // 4) auto hide messages
  setTimeout(function () {
    document.querySelectorAll('.msg').forEach(function (m) { m.style.display = 'none'; });
  }, 7000);

  // 5) confirm before delete / dangerous buttons
  document.querySelectorAll('[data-confirm]').forEach(function (el) {
    el.addEventListener('click', function (e) {
      if (!confirm(el.dataset.confirm)) e.preventDefault();
    });
  });
});
