/* Atlas page: the sample conversation player. Each line of the transcript (li[data-src]) is its own
   recording; they play in order with a short pause (data-gap, ms) before each line, the current line
   lights up and the bars follow the voice. Plays only when the visitor presses the button. */
(function () {
  var box = document.querySelector("[data-player]");
  if (!box) return;
  var btn = box.querySelector(".ax-play");
  var label = box.querySelector(".ax-play-label");
  var time = box.querySelector(".ax-time");
  var bar = box.querySelector(".ax-progress i");
  var meter = box.querySelector(".ax-meter");
  var lines = Array.prototype.slice.call(box.querySelectorAll("li[data-src]"));
  var texts = { play: btn.getAttribute("data-play"), pause: btn.getAttribute("data-pause"), again: btn.getAttribute("data-again") };
  var total = parseFloat(box.getAttribute("data-total")) || 20;
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var N = 36, bars = [];
  for (var k = 0; k < N; k++) { var i = document.createElement("i"); meter.appendChild(i); bars.push(i); }

  var audio = new Audio();
  audio.preload = "auto";
  var ctx = null, analyser = null, data = null;
  var idx = -1, playing = false, gapTimer = null, done = 0, raf = 0;
  var durs = lines.map(function (li) { return parseFloat(li.getAttribute("data-dur")) || 2; });
  var gaps = lines.map(function (li) { return parseFloat(li.getAttribute("data-gap")) || 0; });

  function fmt(s) { s = Math.max(0, Math.round(s)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); }
  time.textContent = fmt(total);

  function elapsed() {
    var t = 0;
    for (var j = 0; j < idx && j < lines.length; j++) t += gaps[j] / 1000 + durs[j];
    if (idx >= 0 && idx < lines.length && !gapTimer && !audio.ended) t += gaps[idx] / 1000 + (audio.currentTime || 0);
    return Math.min(total, t);
  }

  function mark() {
    lines.forEach(function (li, j) {
      li.classList.toggle("is-now", j === idx);
      li.classList.toggle("is-done", j < idx);
    });
  }

  function setLabel(t) { label.textContent = t; btn.setAttribute("aria-label", t); }

  function tick() {
    raf = requestAnimationFrame(tick);
    var e = elapsed();
    bar.style.transform = "scaleX(" + (e / total).toFixed(4) + ")";
    time.textContent = fmt(playing ? total - e : total);
    var speaking = playing && !gapTimer && !audio.paused;
    if (analyser && speaking) {
      analyser.getByteFrequencyData(data);
      for (var b = 0; b < N; b++) {
        var m = Math.abs(b - N / 2) / (N / 2);
        var v = data[Math.floor(2 + m * 36)] / 255;
        bars[b].style.transform = "scaleY(" + Math.max(0.06, Math.min(1, Math.pow(v, 1.6) * 2.2 * (1.1 - m * 0.55))).toFixed(3) + ")";
      }
    } else if (speaking && !reduce) {
      var now = performance.now() / 1000;
      for (var c = 0; c < N; c++) {
        var w = 0.25 + 0.5 * Math.abs(Math.sin(now * 7 + c * 0.7) * Math.sin(now * 3.1 + c * 0.35));
        bars[c].style.transform = "scaleY(" + w.toFixed(3) + ")";
      }
    } else {
      for (var d = 0; d < N; d++) bars[d].style.transform = "scaleY(0.06)";
    }
  }

  function playLine(j) {
    idx = j; mark();
    if (j >= lines.length) return finish();
    clearTimeout(gapTimer);
    gapTimer = setTimeout(function () {
      gapTimer = null;
      audio.src = lines[j].getAttribute("data-src");
      audio.play().catch(function () { stop(); });
    }, gaps[j]);
  }

  function start() {
    if (!ctx && (window.AudioContext || window.webkitAudioContext)) {
      try {
        ctx = new (window.AudioContext || window.webkitAudioContext)();
        var src = ctx.createMediaElementSource(audio);
        analyser = ctx.createAnalyser(); analyser.fftSize = 128; analyser.smoothingTimeConstant = 0.72;
        data = new Uint8Array(analyser.frequencyBinCount);
        src.connect(analyser); analyser.connect(ctx.destination);
      } catch (e) { analyser = null; }
    }
    if (ctx && ctx.state === "suspended") ctx.resume();
    playing = true;
    box.classList.add("is-on", "is-playing");
    setLabel(texts.pause);
    if (!raf) tick();
    if (idx < 0 || idx >= lines.length) playLine(0);
    else if (audio.src && audio.currentTime > 0 && !audio.ended) audio.play();
    else playLine(idx);
  }

  function stop() {
    playing = false;
    clearTimeout(gapTimer); gapTimer = null;
    audio.pause();
    box.classList.remove("is-playing");
    setLabel(texts.play);
  }

  function finish() {
    stop();
    idx = -1; mark();
    box.classList.remove("is-on");
    bar.style.transform = "scaleX(0)";
    setLabel(texts.again);
    cancelAnimationFrame(raf); raf = 0;
    time.textContent = fmt(total);
    for (var d = 0; d < N; d++) bars[d].style.transform = "scaleY(0.06)";
  }

  audio.addEventListener("ended", function () { if (playing) playLine(idx + 1); });
  btn.addEventListener("click", function () { if (playing) stop(); else start(); });
  setLabel(texts.play);
})();
