/* Progressive enhancement only: the app works fully without JavaScript. */
(function () {
  "use strict";
  var $ = function (s) { return document.querySelector(s); };

  var main = $("#main");
  if (main && document.querySelector("#h-triage")) { main.focus(); }

  // Location
  var geoBtn = $("#geo-btn");
  if (geoBtn && navigator.geolocation) {
    geoBtn.hidden = false;
    geoBtn.addEventListener("click", function () {
      var status = $("#geo-status");
      status.textContent = "Finding your location…";
      navigator.geolocation.getCurrentPosition(function (pos) {
        $("#lat").value = pos.coords.latitude.toFixed(5);
        $("#lng").value = pos.coords.longitude.toFixed(5);
        status.textContent = "Location added.";
      }, function () {
        status.textContent = "Could not get your location. Type it in instead.";
      }, { enableHighAccuracy: true, timeout: 10000 });
    });
  }

  // Voice recording
  var recBtn = $("#rec-btn");
  if (recBtn && window.MediaRecorder && navigator.mediaDevices) {
    recBtn.hidden = false;
    var rec = null, chunks = [];
    recBtn.addEventListener("click", function () {
      var status = $("#rec-status");
      if (rec && rec.state === "recording") { rec.stop(); return; }
      navigator.mediaDevices.getUserMedia({ audio: true }).then(function (stream) {
        rec = new MediaRecorder(stream); chunks = [];
        rec.ondataavailable = function (e) { chunks.push(e.data); };
        rec.onstop = function () {
          stream.getTracks().forEach(function (t) { t.stop(); });
          var type = rec.mimeType || "audio/webm";
          var ext = type.indexOf("mp4") > -1 ? "m4a" : (type.indexOf("ogg") > -1 ? "ogg" : "webm");
          var file = new File(chunks, "voice." + ext, { type: type });
          var dt = new DataTransfer(); dt.items.add(file);
          $("#audio").files = dt.files;
          recBtn.textContent = "Record again"; recBtn.setAttribute("aria-pressed", "false");
          status.textContent = "Voice note attached.";
        };
        rec.start();
        recBtn.textContent = "Stop recording"; recBtn.setAttribute("aria-pressed", "true");
        status.textContent = "Recording…";
        setTimeout(function () { if (rec.state === "recording") { rec.stop(); } }, 60000);
      }).catch(function () { status.textContent = "Microphone not available. Upload a file instead."; });
    });
  }

  // Busy state on submit
  var form = $("#report-form");
  if (form) {
    form.addEventListener("submit", function () {
      var b = $("#submit-btn"); b.disabled = true; b.textContent = "Working…";
      $("#busy").textContent = "Analysing your report. This can take up to 30 seconds.";
    });
  }

  // Copy buttons
  document.querySelectorAll("[data-copy]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var el = $(btn.getAttribute("data-copy"));
      var text = el.value !== undefined && el.tagName === "TEXTAREA" ? el.value : el.textContent;
      var done = function (ok) { var s = $("#copy-status"); if (s) { s.textContent = ok ? "Copied." : "Copy failed. Select the text and copy it manually."; } };
      if (navigator.clipboard) { navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(false); }); }
      else { done(false); }
    });
  });

  // Confirm destructive actions (no inline handlers: CSP forbids them)
  document.querySelectorAll("[data-confirm]").forEach(function (btn) {
    btn.addEventListener("click", function (e) { if (!window.confirm(btn.getAttribute("data-confirm"))) { e.preventDefault(); } });
  });
})();
