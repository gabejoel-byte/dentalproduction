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
  }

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

  document.getElementById("calc-date").addEventListener("change", loadProcedures);

  async function init() {
    document.getElementById("calc-date").value = todayISO();
    await loadTreatments();
    await loadProcedures();
  }

  init();
})();
