// Static prototype (Phase 2). The server re-checks everything in Phase 6; this only previews.
const input = document.getElementById("files");
const zone = document.getElementById("dropzone");
const body = document.querySelector("#file-table tbody");

function fmtSize(bytes) {
  return bytes < 1024 ? bytes + " B" : Math.max(1, Math.round(bytes / 1024)) + " KB";
}

function showFiles(fileList) {
  const files = Array.from(fileList).sort((a, b) => a.name.localeCompare(b.name));
  body.replaceChildren();
  if (files.length === 0) {
    body.innerHTML = '<tr class="empty"><td colspan="4">No files chosen yet.</td></tr>';
    return;
  }
  let next = 1;
  for (const f of files) {
    const isPy = f.name.toLowerCase().endsWith(".py");
    const id = isPy ? "S-" + String(next++).padStart(3, "0") : "-";
    const row = body.insertRow();
    [f.name, fmtSize(f.size), id, isPy ? "Ready" : "Skipped"].forEach((text, i) => {
      const cell = row.insertCell();
      cell.textContent = text; // textContent, never innerHTML, for file names
      if (i === 3 && !isPy) cell.className = "skipped";
    });
  }
}

input.addEventListener("change", () => showFiles(input.files));
["dragenter", "dragover"].forEach((e) =>
  zone.addEventListener(e, (ev) => { ev.preventDefault(); zone.classList.add("over"); }));
["dragleave", "drop"].forEach((e) =>
  zone.addEventListener(e, (ev) => { ev.preventDefault(); zone.classList.remove("over"); }));
zone.addEventListener("drop", (ev) => showFiles(ev.dataTransfer.files));

const tau = document.getElementById("tau");
const floor = document.getElementById("floor");
function sync(changed) {
  if (parseFloat(floor.value) > parseFloat(tau.value)) {
    (changed === tau ? floor : tau).value = changed.value; // floor never above threshold
  }
  document.getElementById("tau-out").textContent = parseFloat(tau.value).toFixed(2);
  document.getElementById("floor-out").textContent = parseFloat(floor.value).toFixed(2);
}
tau.addEventListener("input", () => sync(tau));
floor.addEventListener("input", () => sync(floor));
document.getElementById("analysis-form").addEventListener("reset", () =>
  setTimeout(() => { showFiles([]); sync(tau); }, 0));
