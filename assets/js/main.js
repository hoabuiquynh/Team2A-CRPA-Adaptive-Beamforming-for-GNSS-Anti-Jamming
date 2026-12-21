const sections = document.querySelectorAll(".page-section");
const navLinks = document.querySelectorAll(".nav-link");
const currentPage = document.getElementById("current-page");
const languageToggle = document.getElementById("language-toggle");

const pageNames = {
    overview: { vi: "Tổng quan", en: "Overview" },
    theory: { vi: "Cơ sở lý thuyết", en: "Theory" },
    array: { vi: "Mảng anten", en: "Antenna Array" },
    dataset: { vi: "Bộ dữ liệu", en: "Dataset" },
    algorithms: { vi: "Thuật toán", en: "Algorithms" },
    simulator: { vi: "Mô phỏng", en: "Simulator" },
    visualization: { vi: "Trực quan hóa", en: "Visualization" },
    evaluation: { vi: "Đánh giá", en: "Evaluation" }
};

const algorithms = ["Baseline MVDR", "Advanced Robust MVDR"];

const metrics = {
    jammer_suppression_db: "Jammer Suppression (dB)",
    input_inr_db: "Input INR (dB)",
    output_inr_db: "Output INR (dB)",
    inr_improvement_db: "INR Improvement (dB)",
    null_depth_db: "Null Depth (dB)",
    noise_output_power: "Noise Output Power"
};

let currentLanguage = "vi";
let summaryData = null;
let waveformData = [];

const simulator = {
    manifest: null,
    scenario: null
};

const simElements = {
    waveform: document.getElementById("sim-waveform"),
    mode: document.getElementById("sim-mode"),
    idGroup: document.getElementById("sim-id-group"),
    id: document.getElementById("sim-id"),
    run: document.getElementById("sim-run"),
    status: document.getElementById("sim-status"),
    results: document.getElementById("sim-results"),
    antenna: document.getElementById("sim-antenna"),
    algorithm: document.getElementById("sim-algorithm")
};

function simText(vi, en) {
    return currentLanguage === "vi" ? vi : en;
}

function showSection(sectionId) {
    setTimeout(renderPages);
    const target = document.getElementById(sectionId);

    if (!target || !target.classList.contains("page-section")) {
        sectionId = "overview";
    }

    sections.forEach(section => {
        section.classList.toggle("active", section.id === sectionId);
    });

    navLinks.forEach(link => {
        link.classList.toggle("active", link.dataset.section === sectionId);
    });

    if (currentPage) {
        currentPage.textContent = pageNames[sectionId][currentLanguage];
    }

    const activeIndex = Object.keys(pageNames).indexOf(sectionId) + 1;
    const sectionIndex = document.querySelector(`#${sectionId} .section-index`);

    if (sectionIndex) {
        sectionIndex.textContent = `${String(activeIndex).padStart(2, "0")} / 08`;
    }

    if (sectionId === "simulator" && simulator.scenario) {
        requestAnimationFrame(() => renderSimulator(simulator.scenario));
    }

    window.scrollTo({ top: 0, behavior: "smooth" });
}

function setLanguage(language) {
    currentLanguage = language;
    document.documentElement.lang = language;

    document.querySelectorAll("[data-vi][data-en]").forEach(element => {
        element.textContent = element.dataset[language];
    });

    if (languageToggle) {
        languageToggle.textContent = language === "vi" ? "VI / EN" : "EN / VI";
    }

    const activeSection = document.querySelector(".page-section.active");
    if (activeSection && currentPage) {
        currentPage.textContent = pageNames[activeSection.id][language];
    }

    if (simElements.run && !simElements.run.disabled) {
        simElements.run.textContent = simText("Tải kịch bản & xem kết quả", "Load Scenario & View Results");
    }

    if (simulator.scenario) {
        renderSimulator(simulator.scenario);
    }

    sessionStorage.setItem("team2a-language", language);
}

function setSimStatus(message, type = "") {
    if (!simElements.status) return;
    simElements.status.textContent = message;
    simElements.status.className = `data-status ${type}`.trim();
}

function normalizeScenarioId(value) {
    const match = String(value).trim().match(/^(?:scenario_)?(\d+)$/i);
    if (!match) return null;
    return `scenario_${match[1].padStart(4, "0")}`;
}

async function loadScenarioManifest() {
    if (simulator.manifest) return simulator.manifest;

    const response = await fetch("assets/data/demo/manifest.json");
    if (!response.ok) {
        throw new Error("Không thể tải danh sách kịch bản demo (manifest.json).");
    }

    simulator.manifest = await response.json();
    return simulator.manifest;
}

function drawLineChart(canvasId, xValues, yValues, options = {}) {
    const canvas = document.getElementById(canvasId);
    if (!canvas || !Array.isArray(xValues) || !Array.isArray(yValues) || !yValues.length) return;

    const validSeries = yValues.filter(series => Array.isArray(series) && series.length === xValues.length);
    if (!validSeries.length || !xValues.length) return;

    const ctx = canvas.getContext("2d");
    const width = canvas.clientWidth || 500;
    // Nhớ chiều cao gốc: gán canvas.height bên dưới sẽ ghi đè thuộc tính "height"
    canvas.dataset.height ||= canvas.getAttribute("height") || "230";
    const height = Number(canvas.dataset.height) || 230;
    canvas.style.height = `${height}px`;
    const ratio = window.devicePixelRatio || 1;

    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.clearRect(0, 0, width, height);

    const pad = { left: 48, right: 14, top: 16, bottom: options.legend ? 43 : 32 };
    const plotW = width - pad.left - pad.right;
    const plotH = height - pad.top - pad.bottom;

    let minY = Math.min(...validSeries.flat());
    let maxY = Math.max(...validSeries.flat());

    if (options.fixedRange) [minY, maxY] = options.fixedRange;
    if (!Number.isFinite(minY) || !Number.isFinite(maxY)) return;
    if (Math.abs(maxY - minY) < 1e-9) {
        maxY += 1;
        minY -= 1;
    }

    const minX = Math.min(...xValues);
    const maxX = Math.max(...xValues);
    const x = value => pad.left + (value - minX) / (maxX - minX || 1) * plotW;
    const y = value => pad.top + (maxY - value) / (maxY - minY) * plotH;

    ctx.font = "10px 'DM Mono', monospace";
    ctx.lineWidth = 1;
    ctx.strokeStyle = "#20334a";
    ctx.fillStyle = "#8495aa";

    for (let i = 0; i <= 4; i++) {
        const gy = pad.top + plotH * i / 4;
        ctx.beginPath();
        ctx.moveTo(pad.left, gy);
        ctx.lineTo(width - pad.right, gy);
        ctx.stroke();

        const value = maxY - (maxY - minY) * i / 4;
        ctx.fillText(value.toFixed(1), 5, gy + 3);
    }

    ctx.fillText(options.xLabel || "", width - pad.right - 75, height - 7);

    const colors = options.colors || ["#35d6e7", "#45d6a2", "#f0b56d"];

    validSeries.forEach((series, index) => {
        ctx.beginPath();
        series.forEach((value, pointIndex) => {
            const px = x(xValues[pointIndex]);
            const py = y(value);
            if (pointIndex === 0) ctx.moveTo(px, py);
            else ctx.lineTo(px, py);
        });

        ctx.strokeStyle = colors[index % colors.length];
        ctx.lineWidth = 1.8;
        ctx.stroke();
    });

    if (options.markerX !== undefined && options.markerX >= minX && options.markerX <= maxX) {
        const marker = x(options.markerX);
        ctx.save();
        ctx.setLineDash([5, 4]);
        ctx.strokeStyle = "#ffb86b";
        ctx.beginPath();
        ctx.moveTo(marker, pad.top);
        ctx.lineTo(marker, pad.top + plotH);
        ctx.stroke();
        ctx.restore();

        ctx.fillStyle = "#ffb86b";
        ctx.fillText(`${options.markerX.toFixed(0)}°`, Math.min(marker + 4, width - 42), pad.top + 11);
    }

    if (options.legend) {
        const legendY = height - 13;
        let lx = pad.left;

        options.legend.forEach((label, index) => {
            ctx.fillStyle = colors[index % colors.length];
            ctx.fillRect(lx, legendY - 4, 9, 3);
            ctx.fillStyle = "#9aabc0";
            ctx.fillText(label, lx + 14, legendY);
            lx += ctx.measureText(label).width + 34;
        });
    }
}

function drawComplexSeries(canvasId, pairs, xValues, label) {
    if (!Array.isArray(pairs) || !Array.isArray(xValues)) return;

    const real = pairs.map(pair => Number(pair[0]));
    const imag = pairs.map(pair => Number(pair[1]));

    drawLineChart(canvasId, xValues, [real, imag], {
        xLabel: label,
        colors: ["#35d6e7", "#f0b56d"],
        legend: ["Real", "Imaginary"]
    });
}

const $ = id => document.getElementById(id);
const BASE = "Baseline MVDR", ADV = "Advanced Robust MVDR";
const COLORS = ["#8495aa", "#35d6e7", "#45d6a2"];
let simStep = 0, replayTimer;

function showStep(i) {
    simStep = Math.max(0, Math.min(7, i));
    if (!simulator.scenario) simStep = 0;
    document.querySelectorAll("#simulator [data-panel]").forEach((p, k) => p.classList.toggle("on", k === simStep));
    document.querySelectorAll("#simulator [data-step]").forEach((b, k) => {
        b.classList.toggle("on", k === simStep);
        b.disabled = k > 0 && !simulator.scenario;
    });
    $("sim-prev").disabled = simStep === 0;
    $("sim-next").disabled = simStep === 7 || !simulator.scenario;
    if (simulator.scenario) renderSimulator(simulator.scenario);
}

const cards = (id, rows) => $(id).innerHTML = rows.map(([k, v, n = ""]) =>
    `<div><span>${k}</span><strong>${v}</strong><small>${n}</small></div>`).join("");

// Đưa về dB chuẩn hóa (đỉnh = 0 dB). Dữ liệu không âm được coi là biên độ tuyến tính.
function toDb(values) {
    const db = Math.min(...values) >= 0 ? values.map(v => 20 * Math.log10(v + 1e-6)) : values;
    const peak = Math.max(...db);
    return db.map(v => v - peak);
}

// Đồ thị polar: 0° ở trên, góc dương theo chiều kim đồng hồ, thang -60..0 dB
function drawPolar(canvas, angles, series, colors, jammer) {
    const size = canvas.clientWidth || 360, ratio = window.devicePixelRatio || 1;
    canvas.width = canvas.height = size * ratio;
    const c = canvas.getContext("2d"), m = size / 2, R = m - 22;
    c.scale(ratio, ratio);
    const xy = (deg, r) => [m + r * Math.cos(deg * Math.PI / 180), m - r * Math.sin(deg * Math.PI / 180)];
    c.strokeStyle = "#1e3046"; c.fillStyle = "#8495aa"; c.font = "11px sans-serif"; c.textAlign = "center";
    for (let k = 1; k <= 4; k++) { c.beginPath(); c.arc(m, m, R * k / 4, 0, 2 * Math.PI); c.stroke(); }
    for (let a = 0; a < 360; a += 30) {
        c.beginPath(); c.moveTo(m, m); c.lineTo(...xy(a, R)); c.stroke();
        const [x, y] = xy(a, R + 13); c.fillText(a + "°", x, y + 4);
    }
    series.map(toDb).forEach((values, s) => {
        c.strokeStyle = colors[s]; c.lineWidth = 2; c.beginPath();
        values.forEach((db, k) => c.lineTo(...xy(angles[k], R * (Math.max(-60, Math.min(0, db)) + 60) / 60)));
        c.stroke();
    });
    ["-45", "-30", "-15", "0 dB"].forEach((label, k) => c.fillText(label, m + 14, m - R * (k + 1) / 4 + 12));
    c.fillStyle = c.strokeStyle = "#ff6b6b";
    c.setLineDash([5, 4]); c.beginPath(); c.moveTo(m, m); c.lineTo(...xy(jammer, R)); c.stroke();
    c.beginPath(); c.arc(...xy(jammer, R), 6, 0, 2 * Math.PI); c.fill();
}

function drawUCA(angle, positions) {
    const show = k => document.querySelector(`[data-layer="${k}"]`).checked;
    const xy = (deg, r) => [200 + r * Math.cos(deg * Math.PI / 180), 200 - r * Math.sin(deg * Math.PI / 180)];
    const line = (a, b, attr) => `<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" ${attr}/>`;
    const text = (p, s) => `<text x="${p[0]}" y="${p[1]}" text-anchor="middle">${s}</text>`;
    let s = `<circle cx="200" cy="200" r="60" fill="none" stroke="#1e3046"/>`;
    if (show("axis")) s += line([30, 200], [370, 200], 'stroke="#1e3046"') + line([200, 30], [200, 370], 'stroke="#1e3046"');
    if (show("look")) s += line([200, 200], xy(0, 150), 'stroke="#45d6a2" stroke-width="2"') + text(xy(0, 165), "Look 0°");
    if (show("wave")) s += line(xy(angle, 150), xy(angle, 75), 'class="wave"');
    if (show("jam")) s += `<circle cx="${xy(angle, 155)[0]}" cy="${xy(angle, 155)[1]}" r="9" fill="#ff6b6b"/>` + text(xy(angle, 180), `Jammer ${angle}°`);
    if (show("ant")) positions.map(([x, y]) => Math.round(Math.atan2(y, x) * 180 / Math.PI)).forEach((a, i) => {
        const p = xy(a, 60);
        s += `<circle cx="${p[0]}" cy="${p[1]}" r="10" fill="#35d6e7"/>` + text(xy(a + 20, 82), "A" + (i + 1));
    });
    $("sim-uca").innerHTML = `<svg viewBox="0 0 400 400" role="img" aria-label="UCA">${s}</svg>`;
}

function renderSimulator(sc) {
    const meta = sc.metadata, sig = sc.signal, base = sc.algorithms[BASE], adv = sc.algorithms[ADV];
    const jam = Number(sc.jammer_angle_deg);
    const bp = base.beam_pattern, patterns = [bp.before, bp.after, adv.beam_pattern.after];

    if (simStep === 0) cards("sim-metadata", [
        ["Scenario", meta.scenario_id], ["Waveform", meta.waveform], ["Jammer AoA", jam + "°"],
        ["JNR", meta.jnr_db + " dB"], ["Noise power", Number(meta.noise_power).toFixed(2)],
        ...(meta.desired_snr_db != null ? [["Desired SNR", meta.desired_snr_db + " dB"]] : [])]);
    if (simStep === 1) {
        drawUCA(jam, sc.array.antenna_positions);
        cards("sim-system", [["Antennas", sc.array.num_antennas], ["Wavelength", Number(sc.array.wavelength).toFixed(4) + " m"],
            ["Sampling", (sig.fs / 1e6).toFixed(3) + " MHz"]]);
    }
    if (simStep === 2) sig.input_by_antenna.forEach((inp, i) => {
        if ($("sim-domain").value === "time") drawComplexSeries("sim-in" + i, inp.real_imag, sig.time_us, "Time (µs)");
        else drawLineChart("sim-in" + i, sig.frequency_khz, [inp.spectrum_db], { xLabel: "Frequency (kHz)", colors: [COLORS[1]] });
    });
    if (simStep === 3 || simStep === 5) gainTable(simStep === 3 ? "sim-gain-before" : "sim-gain", patterns, jam, simStep === 3 ? 1 : 3);
    if (simStep === 4) $("sim-loading").textContent = `${simText("Kịch bản này: δ thêm bởi Advanced", "This scenario: δ added by Advanced")} = ${Number(adv.diagonal_loading).toExponential(2)}`;
    if (simStep === 3) drawPolar($("sim-polar-before"), bp.angles, [bp.before], [COLORS[0]], jam);
    if (simStep === 4) $("sim-weights").innerHTML = base.weights.real_imag.map((w, i) => {
        const f = ([re, im]) => `${(+re).toFixed(4)} ${im < 0 ? "−" : "+"} j${Math.abs(im).toFixed(4)}`;
        return `<tr><td>A${i + 1}</td><td>${f(w)}</td><td>${f(adv.weights.real_imag[i])}</td></tr>`;
    }).join("");
    if (simStep === 5) {
        const view = $("sim-view").value;
        const groups = view === "overlay" ? [[0, 1, 2]] : view === "side" ? [[0], [1], [2]] : [[+view]];
        $("sim-after").className = view === "side" ? "grid2" : "";
        $("sim-after").innerHTML = groups.map(() => '<canvas class="polar"></canvas>').join("");
        $("sim-after").querySelectorAll("canvas").forEach((cv, k) =>
            drawPolar(cv, bp.angles, groups[k].map(j => patterns[j]), groups[k].map(j => COLORS[j]), jam));
        drawCuts(patterns, jam);
        const out = sc.algorithms[$("sim-algorithm").value].output;
        drawComplexSeries("sim-output-time", out.real_imag, sig.time_us, "Time (µs)");
        drawLineChart("sim-output-spectrum", sig.frequency_khz, [out.spectrum_db], { xLabel: "Frequency (kHz)", colors: [COLORS[2]] });
    }
    if (simStep >= 6) renderMetrics(base.metrics, adv.metrics);
}

// Gain (dB) của từng búp sóng đúng tại góc jammer
function gainTable(id, patterns, jam, count) {
    cards(id, patterns.slice(0, count).map((p, i) => [["Before", "Baseline", "Advanced"][i],
        toDb(p)[Math.round(jam) % 360].toFixed(1) + " dB", simText("Gain tại jammer (thấp hơn tốt hơn)", "Gain at jammer (lower is better)")]));
}

// Đồ thị dB theo góc: toàn dải và phóng to quanh jammer (angles = 0..359)
function drawCuts(patterns, jam) {
    const db = patterns.map(toDb), all = [...Array(360).keys()], near = [...Array(41).keys()].map(k => k - 20);
    const opt = { colors: COLORS, fixedRange: [-80, 5] };
    drawLineChart("sim-cut-full", all, db, { ...opt, xLabel: simText("Góc (°)", "Angle (°)"), markerX: jam });
    drawLineChart("sim-cut-zoom", near, db.map(d => near.map(k => d[(Math.round(jam) + k + 360) % 360])),
        { ...opt, xLabel: simText("Lệch so với jammer (°)", "Offset from jammer (°)"), markerX: 0 });
}

function renderMetrics(b, a) {
    // [key, tên, hướng: 1 cao hơn tốt, -1 thấp hơn tốt, 0 chỉ theo dõi]
    const list = [["jammer_suppression_db", "Jammer suppression (dB)", 1], ["input_inr_db", "Input INR (dB)", 0],
        ["output_inr_db", "Output INR (dB)", -1], ["inr_improvement_db", "INR improvement (dB)", 1],
        ["null_depth_db", "Null depth (dB)", b.null_depth_db < 0 ? -1 : 1],
        ["noise_output_power", "Noise output power", 0], ["output_sinr_db", "Output SINR (dB)", 1],
        ["sinr_improvement_db", "SINR improvement (dB)", 1], ["look_gain_db", "Look-direction gain (dB)", 1], ["latency_ms", "Latency (ms)", -1]]
        .filter(([k]) => b[k] != null && a[k] != null);
    const note = d => d > 0 ? simText("Cao hơn tốt hơn", "Higher is better") : d < 0 ? simText("Thấp hơn tốt hơn", "Lower is better") : simText("Theo dõi", "Monitor");
    const bar = (v, max, i) => `<div style="border:0;padding:0;height:6px;width:${Math.abs(v) / max * 100}%;background:${COLORS[i]}"></div>`;
    cards("sim-metrics", list.map(([k, label, d]) => {
        const max = Math.max(Math.abs(b[k]), Math.abs(a[k])) || 1;
        return [label, `${(+b[k]).toFixed(2)} → ${(+a[k]).toFixed(2)}`, `Baseline${bar(b[k], max, 1)}Advanced${bar(a[k], max, 2)}${note(d)}`];
    }));
    const judged = list.filter(m => m[2]);
    const wins = judged.filter(([k, , d]) => (a[k] - b[k]) * d > 1e-6).map(m => m[1]);
    const losses = judged.filter(([k, , d]) => (b[k] - a[k]) * d > 1e-6).map(m => m[1]);
    const none = simText("không có", "none");
    $("sim-summary").innerHTML = `<p class="simple">${simText("Advanced tốt hơn ở", "Advanced is better on")}: <b>${wins.join(", ") || none}</b></p>
        <p class="simple">${simText("Baseline tốt hơn ở", "Baseline is better on")}: <b>${losses.join(", ") || none}</b></p>
        <table><tr><th>Metric</th><th>Baseline</th><th>Advanced</th></tr>${list.map(([k, l]) => `<tr><td>${l}</td><td>${(+b[k]).toFixed(3)}</td><td>${(+a[k]).toFixed(3)}</td></tr>`).join("")}</table>`;
    fetch("assets/data/summary.json").then(r => r.json()).then(s => {
        const k = "jammer_suppression_db";
        $("sim-summary").insertAdjacentHTML("beforeend", `<p class="simple">${simText("Trung bình Advanced dataset (1.000 kịch bản), suppression", "Advanced dataset (1,000 scenarios) mean suppression")}: Baseline <b>${s[BASE][k].toFixed(2)} dB</b>, Advanced <b>${s[ADV][k].toFixed(2)} dB</b></p>`);
    }).catch(() => {});
    $("sim-again").textContent = simText("Chọn kịch bản khác", "Try another scenario");
}

async function api(path, params) {
    const response = await fetch(`api/${path}?${new URLSearchParams(params)}`);
    if (!response.ok) throw new Error(simText("Lỗi tải dữ liệu. Hãy chạy web bằng: python serve.py", "Load failed. Start the site with: python serve.py"));
    return response.json();
}
const listIds = () => api("list", { set: $("sim-set").value, waveform: simElements.waveform.value });

async function runSimulation() {
    simElements.run.disabled = true;
    try {
        const set = $("sim-set").value, waveform = simElements.waveform.value, ids = await listIds();
        const id = simElements.mode.value === "random" ? ids[Math.floor(Math.random() * ids.length)] : normalizeScenarioId(simElements.id.value);
        if (!ids.includes(id)) throw new Error(simText("Không có kịch bản này trong dataset.", "Scenario not in this dataset."));
        setSimStatus(simText("Đang tính…", "Computing…"), "");
        const scenario = await api("scenario", { set, waveform, id });
        scenario.label = `${set.toUpperCase()} / ${waveform} / ${id}`;
        scenario.params = { set, waveform, id };
        $("e-art").innerHTML = "";
        simulator.scenario = scenario;
        setSimStatus("✓ " + scenario.label, "success");
        showStep(0);
        renderPages();
    } catch (error) {
        setSimStatus(error.message, "error");
    } finally {
        simElements.run.disabled = false;
    }
}

// Trang Visualization (F1–F6) và Evaluation (F7–F8) theo kịch bản đang chọn
function renderPages() {
    const sc = simulator.scenario;
    if (!sc) {
        document.querySelectorAll(".pg-info").forEach(e => e.textContent = simText("Chưa chọn kịch bản. Hãy tải một kịch bản trong Simulator.", "No scenario loaded. Load one in the Simulator."));
        return;
    }
    const sig = sc.signal, base = sc.algorithms[BASE], adv = sc.algorithms[ADV], jam = +sc.jammer_angle_deg;
    document.querySelectorAll(".pg-info").forEach(e => e.textContent = `${sc.label} · JNR ${sc.metadata.jnr_db} dB · AoA ${jam}°`);
    document.querySelectorAll(".pg-body").forEach(e => e.hidden = false);
    const spectrum = (id, values, color) => drawLineChart(id, sig.frequency_khz, [values], { xLabel: "Frequency (kHz)", colors: [color] });
    if ($("visualization").offsetParent) {
        sig.input_by_antenna.forEach((input, i) => {
            drawComplexSeries("v-in" + i, input.real_imag, sig.time_us, "Time (µs)");
            spectrum("v-sp" + i, input.spectrum_db, COLORS[1]);
        });
        const bp = base.beam_pattern;
        drawPolar($("v-polar"), bp.angles, [bp.before, bp.after, adv.beam_pattern.after], COLORS, jam);
        const max = Math.max(...sc.covariance_abs.flat());
        $("v-cov").innerHTML = sc.covariance_abs.map((row, i) => `<tr><th>A${i + 1}</th>${row.map(v => `<td style="background:rgba(53,214,231,${(v / max * 0.6).toFixed(2)})">${v.toFixed(2)}</td>`).join("")}</tr>`).join("");
        const algorithm = sc.algorithms[$("v-alg").value];
        drawComplexSeries("v-out", algorithm.output.real_imag, sig.time_us, "Time (µs)");
        spectrum("v-outsp", algorithm.output.spectrum_db, COLORS[2]);
        drawComplexSeries("v-weights", algorithm.weights.real_imag, [1, 2, 3, 4], "Antenna");
        $("v-wtable").innerHTML = "<tr><th>Antenna</th><th>Complex weight</th><th>Magnitude</th><th>Phase (°)</th></tr>" + algorithm.weights.real_imag.map(([re, im], i) =>
            `<tr><td>A${i + 1}</td><td>${re.toFixed(5)} ${im < 0 ? "−" : "+"} j${Math.abs(im).toFixed(5)}</td><td>${Math.hypot(re, im).toFixed(5)}</td><td>${(Math.atan2(im, re) * 180 / Math.PI).toFixed(2)}</td></tr>`).join("");
    }
    const b = base.metrics, a = adv.metrics;
    const powerRows = [
        ["Jammer · input", "jammer_input_power"],
        ["Jammer · output", "jammer_output_power"],
        ["Noise · input", "noise_input_power"],
        ["Noise · output", "noise_output_power"]
    ];
    const powerMax = Math.max(
        ...powerRows.flatMap(([, key]) => [b[key], a[key]]).map(Number),
        1e-12
    );
    $("e-power").innerHTML = `
        <div class="power-legend">
            <span><i class="baseline"></i>Baseline MVDR</span>
            <span><i class="advanced"></i>Advanced Robust MVDR</span>
        </div>
        ${powerRows.map(([label, key]) => {
            const baselineWidth = Math.min(100, Number(b[key]) / powerMax * 100);
            const advancedWidth = Math.min(100, Number(a[key]) / powerMax * 100);
            return `<div class="power-row">
                <strong>${label}</strong>
                <div class="power-bar-track"><div class="power-bar-fill baseline" style="width:${baselineWidth}%"></div></div>
                <div class="power-bar-track"><div class="power-bar-fill advanced" style="width:${advancedWidth}%"></div></div>
                <small>Baseline ${Number(b[key]).toExponential(2)} · Advanced ${Number(a[key]).toExponential(2)}</small>
            </div>`;
        }).join("")}`;

    $("e-table").innerHTML = "<tr><th>Metric</th><th>Baseline MVDR</th><th>Advanced Robust MVDR</th><th>Interpretation</th></tr>" +
        [["Jammer suppression (dB)", "jammer_suppression_db", "Higher is better"], ["Input INR (dB)", "input_inr_db", "Input condition"], ["Output INR (dB)", "output_inr_db", "Lower is better"],
         ["INR improvement (dB)", "inr_improvement_db", "Higher is better"], ["Null depth (dB)", "null_depth_db", "Higher is deeper"], ["Jammer input power", "jammer_input_power", "Reference"],
         ["Jammer output power", "jammer_output_power", "Lower is better"], ["Noise input power", "noise_input_power", "Reference"], ["Noise output power", "noise_output_power", "Monitor distortion"], ["Weight norm", "weight_norm", "Stability indicator"], ["Output SINR (dB)", "output_sinr_db", "Higher is better"],
         ["SINR improvement (dB)", "sinr_improvement_db", "Higher is better"], ["Look-direction gain (dB)", "look_gain_db", "0 dB = no signal loss"]]
        .filter(([, k]) => b[k] != null && a[k] != null).map(([label, k, note]) => `<tr><td>${label}</td><td>${b[k].toFixed(5)}</td><td>${a[k].toFixed(5)}</td><td>${note}</td></tr>`).join("");
}

function initializeSimulator() {
    const redraw = () => simulator.scenario && renderSimulator(simulator.scenario);
    simElements.mode.addEventListener("change", () => simElements.idGroup.hidden = simElements.mode.value !== "manual");
    const fillIds = () => listIds().then(ids =>
        $("sim-ids").innerHTML = ids.map(id => `<option value="${id}">`).join("")).catch(() => {});
    [simElements.waveform, $("sim-set")].forEach(e => e.addEventListener("change", fillIds));
    $("v-alg").addEventListener("change", renderPages);
    $("e-art-btn").addEventListener("click", async () => {
        if (!simulator.scenario) return;
        $("e-art").textContent = simText("Đang tạo hình…", "Generating figures…");
        try {
            const files = await api("artifacts", simulator.scenario.params);
            $("e-art").innerHTML = files.map(f => f.endsWith(".png") ? `<figure><img src="${f}?t=${Date.now()}" alt="${f}" style="width:100%"><figcaption>${f.split("/").pop()}</figcaption></figure>` : `<p><a href="${f}" target="_blank">${f.split("/").pop()}</a></p>`).join("");
        } catch (error) { $("e-art").textContent = error.message; }
    });
    fillIds();
    simElements.run.addEventListener("click", runSimulation);
    document.querySelectorAll("#simulator [data-step]").forEach(b => b.addEventListener("click", () => showStep(+b.dataset.step)));
    $("sim-prev").addEventListener("click", () => showStep(simStep - 1));
    $("sim-next").addEventListener("click", () => showStep(simStep + 1));
    $("sim-again").addEventListener("click", () => showStep(0));
    ["sim-domain", "sim-view", "sim-algorithm"].forEach(id => $(id).addEventListener("change", redraw));
    document.querySelectorAll("[data-layer]").forEach(x => x.addEventListener("change", redraw));
    $("sim-replay").addEventListener("click", () => {
        clearInterval(replayTimer);
        let k = 0;
        const next = () => { $("sim-view").value = String(k); redraw(); if (++k > 2) clearInterval(replayTimer); };
        next();
        replayTimer = setInterval(next, 1500);
    });
    showStep(0);
}


function formatValue(value) {
    return Number(value).toFixed(3);
}

function loadSummary(data) {
    summaryData = data;

    const summaryContainer = document.getElementById("evaluation-summary");
    const tableBody = document.getElementById("evaluation-table");

    if (!summaryContainer || !tableBody) return;

    summaryContainer.innerHTML = "";
    tableBody.innerHTML = "";

    Object.entries(metrics).forEach(([key, label]) => {
        const baseline = data[algorithms[0]][key];
        const advanced = data[algorithms[1]][key];

        const card = document.createElement("div");
        card.className = "evaluation-card";
        card.innerHTML = `
            <span>${label}</span>
            <strong>${formatValue(advanced)}</strong>
            <small>Advanced Robust MVDR</small>
        `;
        summaryContainer.appendChild(card);

        const row = document.createElement("tr");
        row.innerHTML = `
            <td>${label}</td>
            <td>${formatValue(baseline)}</td>
            <td>${formatValue(advanced)}</td>
        `;
        tableBody.appendChild(row);
    });

    const status = document.getElementById("evaluation-status");
    if (status) status.textContent = "Data loaded from assets/data/summary.json";
}

function parseCSV(text) {
    const lines = text.trim().split(/\r?\n/);
    if (!lines.length || !lines[0]) return [];

    const headers = lines[0].split(",");
    return lines.slice(1).filter(Boolean).map(line => {
        const values = line.split(",");
        return Object.fromEntries(
            headers.map((header, index) => [
                header.trim(),
                values[index]?.trim() ?? ""
            ])
        );
    });
}

function calculateWaveformAverages(rows) {
    const groups = {};

    rows.forEach(row => {
        const key = `${row.waveform}|${row.algorithm}`;

        if (!groups[key]) {
            groups[key] = {
                waveform: row.waveform,
                algorithm: row.algorithm,
                count: 0
            };

            Object.keys(metrics).forEach(metric => {
                groups[key][metric] = 0;
            });
        }

        groups[key].count++;

        Object.keys(metrics).forEach(metric => {
            groups[key][metric] += Number(row[metric] || 0);
        });
    });

    return Object.values(groups).map(group => {
        Object.keys(metrics).forEach(metric => {
            group[metric] /= group.count;
        });
        return group;
    });
}

function renderWaveformChart(metric) {
    const container = document.getElementById("waveform-chart");
    if (!container) return;

    const waveforms = ["CW", "CHIRP", "COMPOSITE"];
    container.innerHTML = "";

    waveforms.forEach(waveform => {
        const group = waveformData.filter(item => item.waveform === waveform);
        const values = algorithms.map(algorithm =>
            group.find(item => item.algorithm === algorithm)
        );

        if (values.some(item => !item)) return;

        const maxValue = Math.max(
            ...values.map(item => Math.abs(item[metric])),
            0.001
        );

        const section = document.createElement("div");
        section.className = "waveform-group";

        const title = document.createElement("div");
        title.className = "waveform-title";
        title.textContent = waveform;
        section.appendChild(title);

        values.forEach((item, index) => {
            const row = document.createElement("div");
            row.className = "bar-row";

            const label = document.createElement("span");
            label.className = "bar-label";
            label.textContent = algorithms[index];

            const track = document.createElement("div");
            track.className = "bar-track";

            const fill = document.createElement("div");
            fill.className = `bar-fill ${index === 1 ? "advanced" : ""}`;
            fill.style.width = `${Math.abs(item[metric]) / maxValue * 100}%`;

            const value = document.createElement("span");
            value.className = "bar-value";
            value.textContent = formatValue(item[metric]);

            track.appendChild(fill);
            row.append(label, track, value);
            section.appendChild(row);
        });

        container.appendChild(section);
    });
}

async function loadEvaluationData() {
    const evaluationStatus = document.getElementById("evaluation-status");
    const visualizationStatus = document.getElementById("visualization-status");

    try {
        const [summaryResponse, csvResponse] = await Promise.all([
            fetch("assets/data/summary.json"),
            fetch("assets/data/scenario_results.csv")
        ]);

        if (!summaryResponse.ok || !csvResponse.ok) {
            throw new Error("Cannot load evaluation files.");
        }

        const summary = await summaryResponse.json();
        const csvText = await csvResponse.text();

        loadSummary(summary);

        const rows = parseCSV(csvText);
        waveformData = calculateWaveformAverages(rows);

        const metricSelect = document.getElementById("waveform-metric");
        if (metricSelect) renderWaveformChart(metricSelect.value);

        if (visualizationStatus) {
            visualizationStatus.textContent = `Loaded ${rows.length} algorithm results from CSV.`;
        }
    } catch (error) {
        if (evaluationStatus) evaluationStatus.textContent = error.message;
        if (visualizationStatus) visualizationStatus.textContent = error.message;
    }
}

function initializeNavigation() {
    navLinks.forEach(link => {
        link.addEventListener("click", event => {
            event.preventDefault();

            const sectionId = link.dataset.section;
            history.pushState(null, "", `#${sectionId}`);
            showSection(sectionId);
        });
    });

    languageToggle?.addEventListener("click", () => {
        setLanguage(currentLanguage === "vi" ? "en" : "vi");
    });

    window.addEventListener("popstate", () => {
        showSection(window.location.hash.slice(1) || "overview");
    });

    window.addEventListener("hashchange", () => {
        showSection(window.location.hash.slice(1) || "overview");
    });
}

function initializeEvaluation() {
    document.getElementById("waveform-metric")?.addEventListener("change", event => {
        renderWaveformChart(event.target.value);
    });
}

window.addEventListener("resize", () => {
    if (!simulator.scenario) return;

    const simulatorSection = document.getElementById("simulator");
    const visualizationSection = document.getElementById("visualization");

    if (simulatorSection?.classList.contains("active")) {
        renderSimulator(simulator.scenario);
    }

    if (visualizationSection?.classList.contains("active")) {
        renderPages();
    }
});

initializeNavigation();
initializeSimulator();

const savedLanguage = sessionStorage.getItem("team2a-language");
setLanguage(savedLanguage === "en" ? "en" : "vi");
showSection(window.location.hash.slice(1) || "overview");