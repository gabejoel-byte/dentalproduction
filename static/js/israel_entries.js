(function () {
  let clinics = [];
  let settings = {};

  const modal = document.getElementById("modal");
  const form = document.getElementById("entry-form");

  function shiftHours(start, end) {
    if (!start || !end) return null;
    const [sh, sm] = start.split(":").map(Number);
    const [eh, em] = end.split(":").map(Number);
    let hours = (eh + em / 60) - (sh + sm / 60);
    if (hours < 0) hours += 24;
    return hours;
  }

  function updatePreview() {
    const clinicId = parseInt(document.getElementById("entry-clinic").value, 10);
    const clinic = clinics.find(c => c.id === clinicId);
    const gross = parseFloat(document.getElementById("entry-gross").value) || 0;
    const override = document.getElementById("entry-wage-override").value;
    const start = document.getElementById("entry-start").value;
    const end = document.getElementById("entry-end").value;

    const vatRate = settings.vat_rate || 1.18;
    const net = gross / vatRate;
    const wage = override !== "" ? parseFloat(override) : (clinic ? net * clinic.pay_percentage : 0);
    const hours = shiftHours(start, end);
    const hourly = hours ? wage / hours : null;

    document.getElementById("pv-net").textContent = fmtMoney(net);
    document.getElementById("pv-wage").textContent = fmtMoney(wage);
    document.getElementById("pv-hours").textContent = hours !== null ? fmtNum(hours) : "–";
    document.getElementById("pv-hourly").textContent = hourly !== null ? fmtMoney(hourly) : "–";
  }

  ["entry-clinic", "entry-gross", "entry-wage-override", "entry-start", "entry-end"].forEach(id => {
    document.getElementById(id).addEventListener("input", updatePreview);
  });

  function openModal(entry) {
    document.getElementById("modal-title").textContent = entry ? "Edit Entry" : "Add Entry";
    document.getElementById("entry-id").value = entry ? entry.id : "";
    document.getElementById("entry-date").value = entry ? entry.entry_date : new Date().toISOString().slice(0, 10);
    document.getElementById("entry-clinic").value = entry ? entry.clinic_id : (clinics[0] ? clinics[0].id : "");
    document.getElementById("entry-gross").value = entry ? entry.gross_production : "";
    document.getElementById("entry-start").value = entry ? (entry.shift_start || "") : "";
    document.getElementById("entry-end").value = entry ? (entry.shift_end || "") : "";
    document.getElementById("entry-status").value = entry ? (entry.status || "") : "";
    document.getElementById("entry-wage-override").value = entry && entry.wage_override !== null ? entry.wage_override : "";
    document.getElementById("entry-file").value = entry ? (entry.file_link || "") : "";
    document.getElementById("entry-notes").value = entry ? (entry.notes || "") : "";
    document.getElementById("delete-btn").classList.toggle("hidden", !entry);
    modal.classList.remove("hidden");
    updatePreview();
  }

  function closeModal() {
    modal.classList.add("hidden");
  }

  document.getElementById("add-btn").addEventListener("click", () => openModal(null));
  document.getElementById("cancel-btn").addEventListener("click", closeModal);

  document.getElementById("delete-btn").addEventListener("click", async () => {
    const id = document.getElementById("entry-id").value;
    if (!id) return;
    if (!confirm("Delete this entry?")) return;
    await Api.del(`/api/israel-entries/${id}`);
    closeModal();
    loadEntries();
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("entry-id").value;
    const payload = {
      entry_date: document.getElementById("entry-date").value,
      clinic_id: parseInt(document.getElementById("entry-clinic").value, 10),
      gross_production: parseFloat(document.getElementById("entry-gross").value) || 0,
      shift_start: document.getElementById("entry-start").value || null,
      shift_end: document.getElementById("entry-end").value || null,
      status: document.getElementById("entry-status").value || null,
      wage_override: document.getElementById("entry-wage-override").value || null,
      file_link: document.getElementById("entry-file").value || null,
      notes: document.getElementById("entry-notes").value || null,
    };
    if (id) {
      await Api.put(`/api/israel-entries/${id}`, payload);
    } else {
      await Api.post("/api/israel-entries", payload);
    }
    closeModal();
    loadEntries();
  });

  function currentFilters() {
    return {
      date_from: document.getElementById("f-date-from").value,
      date_to: document.getElementById("f-date-to").value,
      clinic_id: document.getElementById("f-clinic").value,
    };
  }

  async function loadEntries() {
    const rows = await Api.get("/api/israel-entries" + qs(currentFilters()));
    const tbody = document.querySelector("#entries-table tbody");
    if (rows.length === 0) {
      tbody.innerHTML = `<tr><td colspan="9" class="empty-state">No entries match these filters</td></tr>`;
      return;
    }
    const clinicById = Object.fromEntries(clinics.map(c => [c.id, c.name]));
    tbody.innerHTML = rows.map(r => `
      <tr>
        <td>${fmtDateWithDay(r.entry_date)}</td>
        <td>${clinicById[r.clinic_id] || "?"}</td>
        <td class="num">${fmtMoney(r.gross_production)}</td>
        <td class="num">${fmtMoney(r.net_production)}</td>
        <td class="num">${fmtMoney(r.wage)}${r.wage_override !== null ? ' <span class="badge neutral">override</span>' : ""}</td>
        <td class="num">${r.total_hours !== null ? fmtNum(r.total_hours) : "–"}</td>
        <td class="num">${r.hourly_wage !== null ? fmtMoney(r.hourly_wage) : "–"}</td>
        <td>${r.status ? `<span class="badge positive">${r.status}</span>` : `<span class="badge neutral">Pending</span>`}</td>
        <td><button class="btn small secondary" onclick='editEntry(${r.id})'>Edit</button></td>
      </tr>
    `).join("");
    window._entriesCache = Object.fromEntries(rows.map(r => [r.id, r]));
    document.getElementById("export-link").href = "/api/reports/export/israel-entries.csv" + qs(currentFilters());
  }

  window.editEntry = function (id) {
    openModal(window._entriesCache[id]);
  };

  document.getElementById("apply-filters").addEventListener("click", loadEntries);

  async function init() {
    try {
      clinics = await Api.get("/api/clinics?active=1");
      settings = await Api.get("/api/settings");
    } catch (err) {
      document.querySelector(".main").insertAdjacentHTML("afterbegin",
        `<div class="card" style="border-color:var(--danger); color:var(--danger); margin-bottom:16px;">
          Could not reach the server. Make sure start.bat is still running, then reload this page.
        </div>`);
      return;
    }
    const clinicSelect = document.getElementById("entry-clinic");
    const filterSelect = document.getElementById("f-clinic");
    clinics.forEach(c => {
      clinicSelect.innerHTML += `<option value="${c.id}">${c.name} (${Math.round(c.pay_percentage * 100)}%)</option>`;
      filterSelect.innerHTML += `<option value="${c.id}">${c.name}</option>`;
    });
    loadEntries();
  }

  init();
})();
