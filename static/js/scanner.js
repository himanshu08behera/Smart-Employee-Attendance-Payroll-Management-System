// ===== scanner.js : company side webcam QR scanner =====
// uses the html5-qrcode library to read the QR, then sends it to Django (scan_api)
(function () {
  var result = document.getElementById('result');
  var camMsg = document.getElementById('camMsg');
  var startBtn = document.getElementById('startBtn');
  var stopBtn = document.getElementById('stopBtn');
  var logBox = document.getElementById('recentLog');
  var apiUrl = result.dataset.api;
  var csrf = document.querySelector('[name=csrfmiddlewaretoken]').value;
  var scanner = null;
  var lastText = '';
  var lastTime = 0;
  var busy = false;

  function beep(good) {
    try {
      var ctx = new (window.AudioContext || window.webkitAudioContext)();
      var o = ctx.createOscillator();
      o.frequency.value = good ? 880 : 220;
      o.connect(ctx.destination);
      o.start();
      setTimeout(function () { o.stop(); ctx.close(); }, good ? 140 : 320);
    } catch (e) {}
  }

  function esc(t) { var d = document.createElement('div'); d.textContent = t; return d.innerHTML; }

  function showResult(res) {
    var d = res.data;
    var html = '';
    if (res.ok && d) {
      var pic = d.photo ? '<img class="big-photo" src="' + esc(d.photo) + '">' :
                '<div class="big-avatar">' + esc(d.name.charAt(0)) + '</div>';
      html = pic + '<h2>' + esc(d.name) + '</h2>' +
        '<div>' + esc(d.empid) + ' &bull; ' + esc(d.dept) + ' &bull; ' + esc(d.job) + '</div>' +
        '<h3 style="margin-top:8px">' + esc(d.action) + ' at ' + esc(d.time) + '</h3>' +
        '<div>' + (d.late ? '<span class="badge b-Late">Late</span> ' : '') +
        '<span class="badge b-' + esc(d.status.split(' ')[0]) + '">' + esc(d.status) + '</span>' +
        (d.hours ? ' <span class="badge b-grey">' + d.hours + ' hrs</span>' : '') + '</div>';
      result.className = 'result ok';
      addLog(d);
    } else {
      html = '<i class="bi bi-x-circle" style="font-size:3rem;color:#dc2626"></i><h3>' + esc(res.message) + '</h3>';
      result.className = 'result bad';
    }
    result.innerHTML = html;
    beep(res.ok);
  }

  function addLog(d) {
    if (!logBox) return;
    var empty = logBox.querySelector('.empty');
    if (empty) empty.remove();
    var div = document.createElement('div');
    div.className = 'list-item';
    div.innerHTML = '<div><b>' + esc(d.name) + '</b><br><small style="color:#6b7280">' + esc(d.empid) +
      '</small></div><div style="text-align:right"><span class="badge ' +
      (d.action === 'Check In' ? 'b-ok' : 'b-Inside') + '">' + esc(d.action) + '</span><br><small>' + esc(d.time) + '</small></div>';
    logBox.insertBefore(div, logBox.firstChild);
  }

  function send(text) {
    if (busy) return;
    var now = Date.now();
    if (text === lastText && now - lastTime < 4000) return;   // same QR in front of camera
    lastText = text; lastTime = now; busy = true;
    fetch(apiUrl, {
      method: 'POST',
      headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf},
      body: JSON.stringify({token: text})
    }).then(function (r) { return r.json(); })
      .then(showResult)
      .catch(function () { showResult({ok: false, message: 'Server error. Please try again.'}); })
      .finally(function () { busy = false; });
  }

  function start() {
    if (typeof Html5Qrcode === 'undefined') {
      camMsg.textContent = 'Scanner library could not load (check internet). You can still type the code below.';
      return;
    }
    scanner = new Html5Qrcode('reader');
    camMsg.style.display = 'none';
    scanner.start({facingMode: 'environment'}, {fps: 10, qrbox: {width: 250, height: 250}},
      function (text) { send(text); }, function () {})
      .then(function () { startBtn.style.display = 'none'; stopBtn.style.display = ''; })
      .catch(function (err) {
        camMsg.style.display = '';
        camMsg.textContent = 'Camera could not start. Allow camera permission (works on localhost or https). ' + err;
      });
  }

  function stop() {
    if (!scanner) return;
    scanner.stop().then(function () { scanner.clear(); startBtn.style.display = ''; stopBtn.style.display = 'none';
      camMsg.style.display = ''; camMsg.textContent = 'Camera stopped.'; });
  }

  startBtn.addEventListener('click', start);
  stopBtn.addEventListener('click', stop);

  // manual entry (backup if camera is not working)
  document.getElementById('manualForm').addEventListener('submit', function (e) {
    e.preventDefault();
    var inp = document.getElementById('manualToken');
    if (inp.value.trim()) { lastText = ''; send(inp.value.trim()); inp.value = ''; }
  });

  start();    // start the camera as soon as page opens
})();
