(function () {
  let treatments = [];

  function todayISO() {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  }

  function currentDate() {
    return document.getElementById("calc-date").value || todayISO();
  }

  // --- price list management ---

  async function loadTreatments() {
    treatments = await Api.get("/api/treatments?active=1");
    const select = document.getElementById("treatment-select");
    const current = select.value;
    select.innerHTML = '<option value="">Select treatment...</option>' +
      treatments.map(t => `<option value="${t.id}">${t.name}${t.price !== null ? ` (${fmtMoney(t.price)})` : ""}</option>`).join("");
    select.value = current;

    const allTreatments = await Api.get("/api/treatments");
    const tbody = document.querySelector("#price-list-table tbody");
    tbody.innerHTML = allTreatments.map(t => `
      <tr>
        <td><input dir="auto" value="${t.name}" onchange="updateTreatmentField(${t.id}, 'name', this.value)"></td>
        <td class="num"><input type="number" step="0.01" style="width:100px; text-align:right;" value="${t.price !== null ? t.price : ''}" onchange="updateTreatmentField(${t.id}, 'price', this.value)"></td>
        <td><button class="btn small danger" onclick="removeTreatment(${t.id})">Remove</button></td>
      </tr>
    `).join("");
  }

  window.updateTreatmentField = async function (id, field, value) {
    const payload = {};
    payload[field] = field === "price" ? (value === "" ? null : parseFloat(value)) : value;
    await Api.put(`/api/treatments/${id}`, payload);
    loadTreatments();
  };

  window.removeTreatment = async function (id) {
    if (!confirm("Remove this treatment from the price list?")) return;
    await Api.del(`/api/treatments/${id}`);
    loadTreatments();
  };

  document.getElementById("add-price-btn").addEventListener("click", async () => {
    const name = prompt("Treatment name?");
    if (!name) return;
    const priceStr = prompt("Price (leave blank if unknown)?");
    const price = priceStr && priceStr.trim() !== "" ? parseFloat(priceStr) : null;
    await Api.post("/api/treatments", { name, price });
    loadTreatments();
  });

  document.getElementById("treatment-select").addEventListener("change", (e) => {
    const t = treatments.find(t => String(t.id) === e.target.value);
    document.getElementById("treatment-price").value = t && t.price !== null ? t.price : "";
  });

  // --- daily log ---

  async function loadProcedures() {
    const rows = await Api.get(`/api/daily-procedures?date=${currentDate()}`);
    const tbody = document.querySelector("#procedures-table tbody");
    if (rows.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" class="empty-state">No treatments logged for this day yet</td></tr>`;
    } else {
      tbody.innerHTML = rows.map(r => `
        <tr>
          <td dir="auto">${r.patient_name || ""}</td>
          <td dir="auto">${r.treatment_name || ""}</td>
          <td class="num">${fmtMoney(r.price)}</td>
          <td>${r.comparison_note ? `<span class="badge ${r.comparison_note === 'x' ? 'negative' : 'positive'}">${r.comparison_note}</span>` : ""}</td>
          <td><button class="btn small danger" onclick="deleteProcedure(${r.id})">Delete</button></td>
        </tr>
      `).join("");
    }
    const total = rows.reduce((s, r) => s + r.price, 0);
    document.getElementById("day-total").textContent = fmtMoney(total);
    loadHistory();
  }

  // --- past daily reports ---

  async function loadHistory() {
    const rows = await Api.get("/api/daily-procedures/history");
    const tbody = document.querySelector("#past-reports-table tbody");
    const active = currentDate();
    if (rows.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" class="empty-state">No days logged yet</td></tr>`;
      return;
    }
    tbody.innerHTML = rows.map(r => `
      <tr${r.entry_date === active ? ' style="background:var(--bg-subtle,rgba(47,111,79,.06));"' : ""}>
        <td>${fmtDateWithDay(r.entry_date)}</td>
        <td class="num">${r.patient_count}</td>
        <td class="num">${r.line_count}</td>
        <td class="num">${fmtMoney(r.total)}</td>
        <td style="white-space:nowrap; text-align:right;">
          <button class="btn small secondary" onclick="openDay('${r.entry_date}')">Open</button>
          <button class="btn small secondary" onclick="printDay('${r.entry_date}')">Print</button>
        </td>
      </tr>
    `).join("");
  }

  window.openDay = function (date) {
    document.getElementById("calc-date").value = date;
    resetForm();
    loadProcedures();
    refreshSubmitStatus();
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  window.printDay = function (date) {
    const clinicId = document.getElementById("calc-clinic").value;
    window.open(`/daily-calculator/print${qs({ date, clinic_id: clinicId })}`, "_blank");
  };

  window.deleteProcedure = async function (id) {
    if (!confirm("Delete this line?")) return;
    await Api.del(`/api/daily-procedures/${id}`);
    loadProcedures();
  };

  document.getElementById("add-treatment-btn").addEventListener("click", async () => {
    const treatmentId = document.getElementById("treatment-select").value;
    const treatment = treatments.find(t => String(t.id) === treatmentId);
    const price = parseFloat(document.getElementById("treatment-price").value) || 0;
    const patientName = document.getElementById("patient-name").value.trim();
    const note = document.getElementById("comparison-note").value;

    if (!treatment) {
      alert("Pick a treatment first.");
      return;
    }

    await Api.post("/api/daily-procedures", {
      entry_date: currentDate(),
      patient_name: patientName || null,
      treatment_id: treatment.id,
      treatment_name: treatment.name,
      price,
      comparison_note: note || null,
    });

    // reset treatment/price/note but keep the patient name for the next treatment
    document.getElementById("treatment-select").value = "";
    document.getElementById("treatment-price").value = "";
    document.getElementById("comparison-note").value = "";
    loadProcedures();
  });

  document.getElementById("next-patient-btn").addEventListener("click", () => {
    const input = document.getElementById("patient-name");
    input.value = "";
    input.focus();
  });

  function resetForm() {
    document.getElementById("patient-name").value = "";
    document.getElementById("treatment-select").value = "";
    document.getElementById("treatment-price").value = "";
    document.getElementById("comparison-note").value = "";
  }

  // --- clinics + submit to production ---

  let clinics = [];

  async function loadClinics() {
    clinics = await Api.get("/api/clinics?active=1");
    const select = document.getElementById("calc-clinic");
    select.innerHTML = '<option value="">Select clinic...</option>' +
      clinics.map(c => `<option value="${c.id}">${c.name}</option>`).join("");
  }

  async function refreshSubmitStatus() {
    const clinicId = document.getElementById("calc-clinic").value;
    const statusEl = document.getElementById("submit-status");
    if (!clinicId) {
      statusEl.textContent = "";
      return;
    }
    const existing = await Api.get(`/api/israel-entries?date_from=${currentDate()}&date_to=${currentDate()}&clinic_id=${clinicId}`);
    if (existing.length > 0) {
      const e = existing[0];
      statusEl.textContent = `Already in production for this day: ${fmtMoney(e.gross_production)} (${e.status || "pending"})`;
    } else {
      statusEl.textContent = "Not yet submitted to production for this day.";
    }
  }

  document.getElementById("calc-clinic").addEventListener("change", refreshSubmitStatus);

  function openPrintReport() {
    const clinicId = document.getElementById("calc-clinic").value;
    window.open(`/daily-calculator/print${qs({ date: currentDate(), clinic_id: clinicId })}`, "_blank");
  }

  document.getElementById("print-report-btn").addEventListener("click", openPrintReport);

  document.getElementById("submit-production-btn").addEventListener("click", async () => {
    const clinicId = document.getElementById("calc-clinic").value;
    if (!clinicId) {
      alert("Pick a clinic first so the total knows where to go.");
      return;
    }
    const rows = await Api.get(`/api/daily-procedures?date=${currentDate()}`);
    const total = rows.reduce((s, r) => s + r.price, 0);
    if (total <= 0) {
      alert("Nothing logged for this day yet.");
      return;
    }

    const existing = await Api.get(`/api/israel-entries?date_from=${currentDate()}&date_to=${currentDate()}&clinic_id=${clinicId}`);
    const clinicName = clinics.find(c => String(c.id) === clinicId)?.name || "this clinic";

    if (existing.length > 0) {
      const ok = confirm(
        `${clinicName} already has ${fmtMoney(existing[0].gross_production)} in production for ${currentDate()}. ` +
        `Replace it with today's calculator total of ${fmtMoney(total)} (pending approval)?`
      );
      if (!ok) return;
      await Api.put(`/api/israel-entries/${existing[0].id}`, { gross_production: total, status: null });
    } else {
      await Api.post("/api/israel-entries", {
        clinic_id: parseInt(clinicId, 10),
        entry_date: currentDate(),
        gross_production: total,
        status: null,
      });
    }
    await refreshSubmitStatus();
    openPrintReport();
  });

  document.getElementById("calc-date").addEventListener("change", () => {
    resetForm();
    loadProcedures();
    refreshSubmitStatus();
  });

  async function init() {
    document.getElementById("calc-date").value = todayISO();
    resetForm();
    await loadClinics();
    await loadTreatments();
    await loadProcedures();
    await refreshSubmitStatus();
  }

  init();
})();
