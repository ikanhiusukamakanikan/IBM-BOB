/* ===================================================================
   CV Information Extractor — frontend logic
   =================================================================== */

const API_BASE = "";   // same-origin when served by Flask

// ── DOM refs ─────────────────────────────────────────────────────────────
const cvInput      = document.getElementById("cvInput");
const extractBtn   = document.getElementById("extractBtn");
const clearBtn     = document.getElementById("clearBtn");
const downloadBtn  = document.getElementById("downloadBtn");
const inputError   = document.getElementById("inputError");
const statusMsg    = document.getElementById("statusMsg");
const resultCards  = document.getElementById("resultCards");
const rawResult    = document.getElementById("rawResult");
const rawText      = document.getElementById("rawText");
const dummyButtons = document.getElementById("dummyButtons");

// ── State ────────────────────────────────────────────────────────────────
let lastResult = null;

// ── Init ─────────────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  loadDummyCVList();
  extractBtn.addEventListener("click",  handleExtract);
  clearBtn.addEventListener("click",    handleClear);
  downloadBtn.addEventListener("click", handleDownload);
});

// ── Load dummy CV list ───────────────────────────────────────────────────
async function loadDummyCVList() {
  try {
    const res   = await fetch(`${API_BASE}/api/dummy-cvs`);
    const files = await res.json();

    files.forEach(filename => {
      const btn = document.createElement("button");
      btn.type      = "button";
      btn.className = "btn btn-dummy";
      // Display as "CV-01", "CV-02", etc.
      btn.textContent = filename.replace(".txt", "");
      btn.setAttribute("aria-label", `Muat ${filename}`);
      btn.addEventListener("click", () => loadDummyCV(filename));
      dummyButtons.appendChild(btn);
    });
  } catch {
    // Non-critical: silently ignore if endpoint unreachable at load time
    const notice = document.createElement("span");
    notice.textContent = "(tidak tersedia)";
    notice.style.cssText = "font-size:.78rem;color:#57606a;";
    dummyButtons.appendChild(notice);
  }
}

// ── Load a single dummy CV ───────────────────────────────────────────────
async function loadDummyCV(filename) {
  hideError();
  showStatus("Memuat CV dummy…");
  try {
    const res  = await fetch(`${API_BASE}/api/dummy-cvs/${encodeURIComponent(filename)}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    cvInput.value = data.content;
    hideStatus();
  } catch (err) {
    hideStatus();
    showError(`Gagal memuat CV dummy: ${err.message}`);
  }
}

// ── Extract ──────────────────────────────────────────────────────────────
async function handleExtract() {
  hideError();
  hideResultCards();

  const text = cvInput.value.trim();
  if (!text) {
    showError("Area masukan tidak boleh kosong. Tempelkan teks CV atau gunakan tombol 'Muat CV Dummy'.");
    return;
  }

  setExtracting(true);
  showStatus("Mengirim ke model lokal… ini mungkin memerlukan beberapa detik.", true);

  try {
    const res  = await fetch(`${API_BASE}/api/extract`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ cv_text: text }),
    });

    const data = await res.json();

    if (!res.ok) {
      showError(data.error || `Error ${res.status}: terjadi kesalahan pada server.`);
      return;
    }

    lastResult = data;
    renderResult(data);
    hideStatus();
    downloadBtn.disabled = false;
  } catch (err) {
    showError(
      "Tidak dapat menghubungi server. Pastikan backend Flask sudah berjalan " +
      "(`python backend/app.py`)."
    );
  } finally {
    setExtracting(false);
    hideStatus();
  }
}

// ── Clear ────────────────────────────────────────────────────────────────
function handleClear() {
  cvInput.value = "";
  hideError();
  hideStatus();
  hideResultCards();
  downloadBtn.disabled = true;
  lastResult = null;
}

// ── Download JSON ─────────────────────────────────────────────────────────
function handleDownload() {
  if (!lastResult) return;
  const blob = new Blob(
    [JSON.stringify(lastResult, null, 2)],
    { type: "application/json" }
  );
  const url  = URL.createObjectURL(blob);
  const link = document.createElement("a");
  const name = lastResult.nama
    ? `cv-${lastResult.nama.replace(/\s+/g, "_").toLowerCase()}.json`
    : "cv-result.json";
  link.href     = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
}

// ── Render result cards ───────────────────────────────────────────────────
function renderResult(data) {
  // Name
  const namaEl = document.getElementById("cardNama");
  namaEl.textContent = data.nama || "Tidak ditemukan";
  namaEl.style.color = data.nama ? "#1f2328" : "#57606a";

  // List fields
  renderList("cardPendidikan",  data.pendidikan);
  renderList("cardPengalaman",  data.pengalaman);
  renderList("cardKeahlian",    data.keahlian);
  renderList("cardSertifikasi", data.sertifikasi);

  resultCards.hidden  = false;
  rawResult.hidden    = true;

  // Show raw fallback if parse failed
  if (data._parse_error) {
    rawText.textContent = data._raw || "(kosong)";
    rawResult.hidden    = false;
  }
}

function renderList(elId, items) {
  const ul = document.getElementById(elId);
  ul.innerHTML = "";

  if (!items || items.length === 0) {
    ul.classList.add("empty-list");
    return;
  }
  ul.classList.remove("empty-list");

  items.forEach(item => {
    const li = document.createElement("li");
    li.textContent = item;
    ul.appendChild(li);
  });
}

// ── UI helpers ────────────────────────────────────────────────────────────
function setExtracting(active) {
  extractBtn.disabled = active;
  const label   = extractBtn.querySelector(".btn-label");
  const spinner = extractBtn.querySelector(".btn-spinner");
  label.textContent  = active ? "Mengekstrak…" : "Ekstrak Informasi";
  spinner.hidden     = !active;
}

function showError(msg) {
  inputError.textContent = msg;
  inputError.hidden      = false;
}
function hideError() { inputError.hidden = true; }

function showStatus(msg, withSpinner = false) {
  statusMsg.innerHTML = "";
  if (withSpinner) {
    const sp = document.createElement("span");
    sp.className = "status-spinner";
    sp.setAttribute("aria-hidden", "true");
    statusMsg.appendChild(sp);
  }
  const txt = document.createTextNode(msg);
  statusMsg.appendChild(txt);
  statusMsg.hidden = false;
}
function hideStatus() { statusMsg.hidden = true; }

function hideResultCards() {
  resultCards.hidden = true;
  rawResult.hidden   = true;
}
