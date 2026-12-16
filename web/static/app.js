"use strict";
const $ = (id) => document.getElementById(id);
const MIB = 1024 * 1024;
const num = (value, digits) =>
  value.toLocaleString("vi-VN", { minimumFractionDigits: digits, maximumFractionDigits: digits });
const ms = (value) => num(value, value >= 100 ? 0 : value >= 10 ? 1 : 2);
const times = (value) => num(value, 2) + "×";
const label = (threads) => (threads ? `${threads} luồng` : "Tuần tự");

let info;
let picture;        // {rgb, width, height, plain: canvas}
let clip;           // {bytes, type, url, plain: canvas or null}
let current;        // last finished run
let animation = 0;

/* ---------- charts and table; rows: {threads, actual, time, min, max} ---------- */

function showTip(event, text) {
  const tip = $("tip");
  tip.textContent = text;
  tip.hidden = false;
  const box = tip.getBoundingClientRect();
  const anchor = event.currentTarget.getBoundingClientRect();
  const x = event.clientX || anchor.left + anchor.width / 2;
  const y = event.clientY || anchor.top;
  tip.style.left = Math.max(8, Math.min(x + 12, innerWidth - box.width - 8)) + "px";
  tip.style.top = Math.max(8, y - box.height - 12) + "px";
}

function addTip(element, text) {
  element.setAttribute("tabindex", "0");
  element.setAttribute("aria-label", text.replaceAll("\n", ", "));
  for (const type of ["pointermove", "focus"]) element.addEventListener(type, (e) => showTip(e, text));
  for (const type of ["pointerleave", "blur"]) element.addEventListener(type, () => { $("tip").hidden = true; });
}

const describe = (row, base) =>
  `${label(row.threads)}: ${ms(row.time)} ms\nNhanh nhất–chậm nhất: ${ms(row.min)}–${ms(row.max)} ms\nTăng tốc: ${times(base / row.time)}`;

function drawTimes(target, rows) {
  const longest = Math.max(...rows.map((row) => row.time));
  target.className = "bars";
  target.replaceChildren();
  for (const row of rows) {
    const name = document.createElement("div");
    name.className = "name";
    name.textContent = label(row.threads);
    const track = document.createElement("div");
    track.className = "track";
    const bar = document.createElement("div");
    bar.className = "bar";
    bar.style.width = (100 * row.time) / longest + "%";
    bar.style.background = row.threads ? "var(--par)" : "var(--seq)";
    const value = document.createElement("span");
    value.className = "value";
    value.textContent = ms(row.time);
    track.append(bar, value);
    addTip(track, describe(row, rows[0].time));
    target.append(name, track);
  }
}

function svg(tag, attributes, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const key in attributes) node.setAttribute(key, attributes[key]);
  if (text !== undefined) node.textContent = text;
  return node;
}

function drawSpeedup(target, rows) {
  const base = rows[0].time;
  const points = rows.slice(1).map((row) => ({ row, x: row.threads, y: base / row.time }));
  const W = 460, H = 250, left = 34, right = 24, top = 16, bottom = 40;
  const best = points.reduce((a, b) => (b.y > a.y ? b : a));
  const maxX = Math.max(2, points[points.length - 1].x);
  const step = best.y > 12 ? 4 : best.y > 5 ? 2 : 1;
  const maxY = Math.max(2, Math.ceil((best.y * 1.25) / step) * step);
  const px = (x) => left + ((x - 1) / (maxX - 1)) * (W - left - right);
  const py = (y) => H - bottom - (y / maxY) * (H - top - bottom);

  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "group", "aria-label": "Tăng tốc theo số luồng" });
  for (let y = 0; y <= maxY; y += step) {
    root.append(svg("line", { x1: left, x2: W - right, y1: py(y), y2: py(y), class: y ? "grid" : "base" }));
    root.append(svg("text", { x: left - 8, y: py(y) + 4, "text-anchor": "end" }, y + "×"));
  }
  for (const point of points)
    root.append(svg("text", { x: px(point.x), y: H - bottom + 18, "text-anchor": "middle" }, point.x));
  root.append(svg("text", { x: (left + W - right) / 2, y: H - 4, "text-anchor": "middle" }, "Số luồng"));

  // Ideal scaling (speedup = threads) leaves the plot once it passes maxY.
  const end = Math.min(maxX, maxY);
  root.append(svg("line", { x1: px(1), y1: py(1), x2: px(end), y2: py(end), class: "ideal" }));
  const nearRight = px(end) > W - 110;
  root.append(svg("text", {
    x: px(end) + (nearRight ? -10 : 8), y: py(end) + (nearRight ? 2 : 10), "text-anchor": nearRight ? "end" : "start",
  }, "Lý tưởng"));

  root.append(svg("polyline", { points: points.map((p) => `${px(p.x)},${py(p.y)}`).join(" "), class: "line" }));
  for (const point of points) {
    const group = svg("g", {});
    group.append(svg("circle", { cx: px(point.x), cy: py(point.y), r: 12, fill: "transparent" }));
    group.append(svg("circle", { cx: px(point.x), cy: py(point.y), r: 5, class: "dot" }));
    addTip(group, describe(point.row, base));
    root.append(group);
  }
  root.append(svg("text", { x: px(best.x), y: py(best.y) + 22, "text-anchor": best.x === maxX ? "end" : "middle", class: "val" }, times(best.y)));
  target.replaceChildren(root);
}

function drawTable(target, rows, bytes) {
  const table = document.createElement("table");
  const add = (cells, tag) => {
    const tr = table.insertRow();
    for (const cell of cells) {
      const node = document.createElement(tag);
      node.textContent = cell;
      tr.append(node);
    }
  };
  add(["Cấu hình", "Thời gian (ms)", "Nhanh nhất–chậm nhất", "Thông lượng (MiB/s)", "Tăng tốc", "Hiệu suất"], "th");
  for (const row of rows) {
    const speedup = rows[0].time / row.time;
    add([
      label(row.threads) + (row.threads && row.actual !== row.threads ? ` (thực tế ${row.actual})` : ""),
      ms(row.time), `${ms(row.min)}–${ms(row.max)}`, num(row.throughput ?? bytes / MIB / (row.time / 1000), 0),
      times(speedup), row.threads ? num((100 * speedup) / row.threads, 0) + "%" : "–",
    ], "td");
  }
  target.replaceChildren(table);
}

/* ---------- images ---------- */

function canvasOf(width, height) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  return canvas;
}

async function loadPicture(blob) {
  const bitmap = await createImageBitmap(blob);
  const plain = canvasOf(bitmap.width, bitmap.height);
  const context = plain.getContext("2d", { willReadFrequently: true });
  context.fillStyle = "#fff";
  context.fillRect(0, 0, plain.width, plain.height);
  context.drawImage(bitmap, 0, 0);
  const rgba = context.getImageData(0, 0, plain.width, plain.height).data;
  const rgb = new Uint8Array(plain.width * plain.height * 3);
  for (let from = 0, to = 0; from < rgba.length; from += 4) {
    rgb[to++] = rgba[from];
    rgb[to++] = rgba[from + 1];
    rgb[to++] = rgba[from + 2];
  }
  return { rgb, width: plain.width, height: plain.height, plain };
}

function canvasFromRgb(rgb, width, height) {
  const canvas = canvasOf(width, height);
  const image = new ImageData(width, height);
  for (let from = 0, to = 0; from < rgb.length; to += 4) {
    image.data[to] = rgb[from++];
    image.data[to + 1] = rgb[from++];
    image.data[to + 2] = rgb[from++];
    image.data[to + 3] = 255;
  }
  canvas.getContext("2d").putImageData(image, 0, 0);
  return canvas;
}

// Synthetic data has no picture: a flat field stands for input, noise for output.
function placeholderViews() {
  const plain = canvasOf(640, 360);
  const context = plain.getContext("2d");
  context.fillStyle = "#9dc8f7";
  context.fillRect(0, 0, 640, 360);
  const noise = new Uint8Array(160 * 90 * 3);
  crypto.getRandomValues(noise.subarray(0, 43200));
  return { plain, cipher: canvasFromRgb(noise, 160, 90) };
}

// A video is encrypted as a file (its raw bytes), not frame by frame; one frame
// is grabbed only to have a picture for the replay. Null if it cannot be decoded.
function grabFrame(url) {
  return new Promise((resolve) => {
    const video = document.createElement("video");
    const finish = (canvas) => { clearTimeout(timer); resolve(canvas); };
    const timer = setTimeout(() => finish(null), 8000);
    video.muted = true;
    video.preload = "auto";
    video.onerror = () => finish(null);
    video.onloadeddata = () => {
      if (!video.videoWidth) return finish(null);
      video.onseeked = () => {
        const canvas = canvasOf(video.videoWidth, video.videoHeight);
        canvas.getContext("2d").drawImage(video, 0, 0);
        finish(canvas);
      };
      video.currentTime = Number.isFinite(video.duration) ? Math.min(1, video.duration / 2) : 0.01;
    };
    video.src = url;
  });
}

function drawInto(canvas, image, smooth) {
  const scale = Math.min(1, 720 / image.width);
  canvas.width = Math.max(1, Math.round(image.width * scale));
  canvas.height = Math.max(1, Math.round(image.height * scale));
  const context = canvas.getContext("2d");
  context.imageSmoothingEnabled = smooth;
  context.drawImage(image, 0, 0, canvas.width, canvas.height);
}

/* ---------- replay ---------- */

// schedule(static) gives each thread one contiguous run of blocks, i.e. one
// horizontal band of the image. `done` is the share of each band finished.
function drawLane(canvas, views, bands, done) {
  const { width, height } = canvas;
  const context = canvas.getContext("2d");
  context.imageSmoothingEnabled = true;
  context.drawImage(views.plain, 0, 0, width, height);
  context.imageSmoothingEnabled = false;
  for (let band = 0; band < bands; band++) {
    const top = (band * height) / bands;
    const size = (height / bands) * done;
    const scale = views.cipher.height / height;
    if (size > 0)
      context.drawImage(views.cipher, 0, top * scale, views.cipher.width, size * scale, 0, top, width, size);
    if (bands > 1) {
      context.fillStyle = "rgba(255,255,255,.9)";
      if (band) context.fillRect(0, Math.round(top) - 1, width, 2);
      if (height / bands >= 16) {
        context.fillStyle = "rgba(0,0,0,.7)";
        context.fillRect(4, top + 3, 30, 14);
        context.fillStyle = "#fff";
        context.font = "11px system-ui, sans-serif";
        context.fillText("T" + band, 9, top + 14);
      }
    }
  }
}

function replay() {
  cancelAnimationFrame(animation);
  const { rows, views } = current;
  const threads = Number(document.querySelector("#raceThreads input:checked").value);
  const sequential = rows[0].time;
  const row = rows.find((item) => item.threads === threads);
  const longest = Math.max(sequential, row.time);
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const screenMs = Math.max(4000, longest);      // never faster than reality
  const slow = screenMs / longest;

  $("parName").textContent = `Song song, ${label(threads)}`;
  $("raceNote").textContent =
    (slow > 1.05 ? `Phát chậm ${num(slow, 0)} lần so với thực tế, cùng tỉ lệ cho hai bên. ` : "Phát đúng tốc độ thực tế. ") +
    (current.videoUrls ? "Khung hình chỉ để minh họa: video được mã hóa theo các byte của file, không theo từng khung hình. " : "") +
    "Thời lượng lấy từ kết quả đo; tiến độ của từng luồng (T0, T1…) là minh họa, coi như các luồng chạy đều nhau.";

  for (const canvas of [$("seqCanvas"), $("parCanvas")]) {
    const scale = Math.min(1, 720 / views.plain.width);
    canvas.width = Math.max(1, Math.round(views.plain.width * scale));
    canvas.height = Math.max(1, Math.round(views.plain.height * scale));
  }
  const started = performance.now();
  const frame = (now) => {
    const elapsed = still ? longest : Math.max(0, now - started) / slow;
    drawLane($("seqCanvas"), views, 1, Math.min(1, elapsed / sequential));
    drawLane($("parCanvas"), views, row.actual, Math.min(1, elapsed / row.time));
    $("seqClock").textContent = ms(Math.min(elapsed, sequential)) + " ms" + (elapsed >= sequential ? ", xong" : "");
    $("parClock").textContent = ms(Math.min(elapsed, row.time)) + " ms" + (elapsed >= row.time ? ", xong" : "");
    if (elapsed < longest) animation = requestAnimationFrame(frame);
  };
  frame(started);
}

/* ---------- running ---------- */

function setStatus(text, isError) {
  $("status").textContent = text;
  $("status").parentElement.classList.toggle("error", Boolean(isError));
}

async function measure(source, threads, runs) {
  const upload = source === "image" ? picture.rgb : source === "video" ? clip.bytes : null;
  const query = new URLSearchParams({ threads: threads.join(","), runs });
  if (!upload) query.set("size", Number(source) * MIB);
  const response = await fetch("/api/run?" + query, {
    method: "POST",
    headers: { "Content-Type": "application/octet-stream" },
    body: upload,
  });
  if (!response.ok) throw new Error((await response.json()).error);

  const result = { rows: [], identical: true, recovered: null };
  const total = runs * (threads.length + 1);
  let finished = 0;
  const handle = (event) => {
    if (event.event === "start") {
      result.bytes = event.bytes;
      result.blocks = event.blocks;
    } else if (event.event === "run") {
      $("progress").value = ++finished / total;
      setStatus(`Đang đo: ${label(event.threads)}, lần ${event.run}/${runs}`);
    } else if (event.event === "result") {
      result.rows.push({ threads: event.threads, actual: event.actual, time: event.median, min: event.min, max: event.max });
      result.identical = result.identical && event.identical;
    } else if (event.event === "done") {
      result.recovered = event.recovered;
    } else if (event.event === "error") {
      throw new Error(event.message);
    }
  };

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    const lines = buffer.split("\n");
    buffer = lines.pop();
    lines.filter(Boolean).forEach((line) => handle(JSON.parse(line)));
  }
  if (result.recovered === null) throw new Error("Phép đo bị ngắt giữa chừng.");
  return result;
}

async function getBytes(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error("Không tải được " + path);
  return new Uint8Array(await response.arrayBuffer());
}

function chips(target, name, values, selected, text) {
  target.replaceChildren(...values.map((value) => {
    const wrap = document.createElement("label");
    const input = document.createElement("input");
    input.type = "radio";
    input.name = name;
    input.value = value;
    input.checked = value === selected;
    const span = document.createElement("span");
    span.textContent = text(value);
    wrap.append(input, span);
    return wrap;
  }));
}

function showResult(result) {
  current = result;
  const { rows, bytes } = result;
  const base = rows[0].time;
  const best = rows.slice(1).reduce((a, b) => (b.time < a.time ? b : a));
  $("live").hidden = false;
  $("speedup").textContent = times(base / best.time);
  $("speedupNote").textContent = `tăng tốc cao nhất, đạt ở ${label(best.threads)}`;
  const tiles = [
    ["Tuần tự", ms(base) + " ms"],
    [`Song song, ${label(best.threads)}`, ms(best.time) + " ms"],
    ["Dữ liệu", num(bytes / MIB, 1) + " MiB"],
    ["Số khối AES", result.blocks.toLocaleString("vi-VN")],
  ];
  $("tiles").replaceChildren(...tiles.map(([name, value]) => {
    const box = document.createElement("div");
    const dt = document.createElement("dt");
    const dd = document.createElement("dd");
    dt.textContent = name;
    dd.textContent = value;
    box.append(dt, dd);
    return box;
  }));
  drawTimes($("liveTime"), rows);
  drawSpeedup($("liveSpeedup"), rows);
  drawTable($("liveTable"), rows, bytes);

  const checks = [
    [result.identical, "Bản mã song song trùng từng byte với bản tuần tự ở mọi số luồng", "Bản mã song song KHÁC bản tuần tự"],
    [result.recovered, "Giải mã khôi phục đúng toàn bộ dữ liệu gốc", "Giải mã KHÔNG khôi phục đúng dữ liệu gốc"],
  ];
  $("checks").replaceChildren(...checks.map(([ok, pass, fail]) => {
    const item = document.createElement("li");
    const mark = document.createElement("b");
    mark.textContent = ok ? "✓ Đạt" : "✗ Lỗi";
    item.className = ok ? "" : "fail";
    item.append(mark, ok ? pass : fail);
    return item;
  }));
  const urls = result.videoUrls;
  $("thumbs").hidden = !result.recoveredView && !urls;
  for (const [canvas, video, index] of [["tPlain", "vPlain", 0], ["tRecovered", "vRecovered", 1]]) {
    $(canvas).hidden = Boolean(urls);
    $(video).hidden = !urls;
    if (urls) $(video).src = urls[index];
    else $(video).removeAttribute("src");
  }
  if (urls) drawInto($("tCipher"), result.views.cipher, false);
  if (result.recoveredView) {
    drawInto($("tPlain"), result.views.plain, true);
    drawInto($("tCipher"), result.views.cipher, false);
    drawInto($("tRecovered"), result.recoveredView, true);
  }
  chips($("raceThreads"), "race", rows.slice(1).map((row) => row.threads), best.threads, label);
  replay();
}

$("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = new FormData($("form"));
  const source = data.get("source");
  const threads = data.getAll("threads").map(Number);
  if (!threads.length) return setStatus("Hãy chọn ít nhất một số luồng.", true);
  if (source === "video" && !clip) return setStatus("Hãy chọn một video trước.", true);
  const used = picture;
  const usedClip = clip;
  $("run").disabled = true;
  $("file").disabled = $("videoFile").disabled = true;
  $("progress").hidden = false;
  $("progress").removeAttribute("value");
  setStatus("Đang chuẩn bị dữ liệu…");
  cancelAnimationFrame(animation);
  try {
    const result = await measure(source, threads, Number(data.get("runs")));
    if (source === "image") {
      const [cipher, recovered] = await Promise.all([getBytes("/api/cipher"), getBytes("/api/recovered")]);
      result.views = { plain: used.plain, cipher: canvasFromRgb(cipher, used.width, used.height) };
      result.recoveredView = canvasFromRgb(recovered, used.width, used.height);
    } else {
      result.views = placeholderViews();
    }
    if (source === "video") {
      const [cipher, recovered] = await Promise.all([getBytes("/api/cipher"), getBytes("/api/recovered")]);
      if (usedClip.plain) result.views.plain = usedClip.plain;
      // Show real ciphertext bytes as pixels when there are enough of them.
      const shown = 320 * 180 * 3;
      if (cipher.length >= shown) result.views.cipher = canvasFromRgb(cipher.subarray(0, shown), 320, 180);
      if (current?.videoUrls) URL.revokeObjectURL(current.videoUrls[1]);
      result.videoUrls = [usedClip.url, URL.createObjectURL(new Blob([recovered], { type: usedClip.type }))];
    }
    showResult(result);
    setStatus("Đo xong.");
  } catch (error) {
    setStatus("Không đo được: " + error.message, true);
  } finally {
    $("run").disabled = false;
    $("file").disabled = $("videoFile").disabled = false;
    $("progress").hidden = true;
  }
});

$("raceThreads").addEventListener("change", replay);
$("replay").addEventListener("click", replay);
$("source").addEventListener("change", () => {
  const source = new FormData($("form")).get("source");
  $("fileRow").hidden = source !== "image";
  $("videoRow").hidden = source !== "video";
  $("sizeRow").hidden = source === "image" || source === "video";
});
$("videoFile").addEventListener("change", async () => {
  const file = $("videoFile").files[0];
  if (!file) return;
  if (!file.size || file.size > 256 * MIB) return setStatus("Video phải có dung lượng từ 1 byte đến 256 MiB.", true);
  $("run").disabled = true;
  setStatus("Đang đọc video…");
  try {
    const url = URL.createObjectURL(file);
    clip = { bytes: new Uint8Array(await file.arrayBuffer()), type: file.type, url, plain: await grabFrame(url) };
    $("videoName").textContent = `${file.name} (${num(file.size / MIB, 1)} MiB)`;
    setStatus(clip.plain ? "" : "Trình duyệt không phát được video này, nhưng vẫn mã hóa và đo được.");
  } catch {
    setStatus("Không đọc được video này.", true);
  } finally {
    $("run").disabled = false;
  }
});
$("file").addEventListener("change", async () => {
  const file = $("file").files[0];
  if (!file) return;
  try {
    picture = await loadPicture(file);
    $("fileName").textContent = `${file.name} (${picture.width}×${picture.height})`;
    setStatus("");
  } catch {
    setStatus("Trình duyệt không đọc được ảnh này.", true);
  }
});

function showRecorded() {
  const mib = Number(document.querySelector("#recordedSize input:checked").value);
  const rows = info.recorded.rows.filter((row) => row.mib === mib).sort((a, b) => a.threads - b.threads);
  drawTimes($("recTime"), rows);
  drawSpeedup($("recSpeedup"), rows);
  drawTable($("recTable"), rows, mib * MIB);
}
$("recordedSize").addEventListener("change", showRecorded);

(async () => {
  $("run").disabled = true;
  try {
    info = await (await fetch("/api/info")).json();
    const cores = info.physical ? `${info.physical} nhân, ` : "";
    $("machine").textContent = `Máy này: ${info.cpu} (${cores}${info.logical} luồng phần cứng).`;
    $("recordedNote").textContent = `Đo trên ${info.recorded.cpu}, trung bình 10 lần. Đây là số liệu có sẵn trong repo, không phải của máy này.`;
    const counts = [...new Set([1, 2, 4, 8, 16, info.logical])].filter((n) => n <= Math.max(16, info.logical) && n <= 64).sort((a, b) => a - b);
    chips($("threads"), "threads", counts, null, String);
    for (const input of $("threads").querySelectorAll("input")) {
      input.type = "checkbox";
      input.checked = Number(input.value) <= info.logical;
    }
    const sizes = [...new Set(info.recorded.rows.map((row) => row.mib))];
    chips($("recordedSize"), "recorded", sizes, sizes[sizes.length - 1], (n) => n + " MiB");
    showRecorded();
    picture = await loadPicture(await (await fetch("/sample.png")).blob());
    $("fileName").textContent = `Ảnh mẫu của dự án (${picture.width}×${picture.height})`;
    $("run").disabled = false;
  } catch (error) {
    setStatus("Không kết nối được với server: " + error.message, true);
  }
})();
