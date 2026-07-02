(function () {
  async function loadClinics() {
    const rows = await Api.get("/api/clinics");
    const tbody = document.querySelector("#clinics-table tbody");
    tbody.innerHTML = rows.map(c => `
      <tr>
        <td><input value="${c.name}" onchange="updateClinic(${c.id}, 'name', this.value)"></td>
        <td>
          <select onchange="updateClinic(${c.id}, 'country', this.value)">
            <option value="Israel" ${c.country === "Israel" ? "selected" : ""}>Israel</option>
            <option value="USA" ${c.country === "USA" ? "selected" : ""}>USA</option>
          </select>
        </td>
        <td class="num"><input type="number" step="1" style="width:80px; text-align:right;" value="${Math.round(c.pay_percentage * 100)}" onchange="updateClinicPct(${c.id}, this.value)"> %</td>
        <td><input type="checkbox" ${c.active ? "checked" : ""} onchange="updateClinic(${c.id}, 'active', this.checked)"></td>
      </tr>
    `).join("");
  }

  window.updateClinic = async function (id, field, value) {
    await Api.put(`/api/clinics/${id}`, { [field]: value });
  };
  window.updateClinicPct = async function (id, pct) {
    await Api.put(`/api/clinics/${id}`, { pay_percentage: parseFloat(pct) / 100 });
  };

  document.getElementById("add-clinic-btn").addEventListener("click", async () => {
    const name = prompt("Clinic name?");
    if (!name) return;
    await Api.post("/api/clinics", { name, country: "Israel", pay_percentage: 0.5 });
    loadClinics();
  });

  async function loadRates() {
    const rows = await Api.get("/api/exchange-rates");
    const tbody = document.querySelector("#rates-table tbody");
    tbody.innerHTML = rows.map(r => `
      <tr>
        <td>${fmtMonth(r.month.slice(0, 7))}</td>
        <td class="num">${r.usd_to_nis}</td>
        <td><button class="btn small danger" onclick="deleteRate('${r.month}')">Remove</button></td>
      </tr>
    `).join("");
  }

  window.deleteRate = async function (month) {
    if (!confirm("Remove this exchange rate?")) return;
    await Api.del(`/api/exchange-rates/${month}`);
    loadRates();
  };

  document.getElementById("add-rate-btn").addEventListener("click", async () => {
    const month = document.getElementById("new-rate-month").value;
    const rate = document.getElementById("new-rate-value").value;
    if (!month || !rate) return;
    await Api.put(`/api/exchange-rates/${month}-01`, { usd_to_nis: parseFloat(rate) });
    loadRates();
  });

  const SETTINGS_META = {
    vat_rate: { label: "VAT Rate (e.g. 1.18 = 18% VAT)", step: 0.01 },
    missed_hours_per_day: { label: "Missed Hours / Day (USA trips)", step: 0.5 },
    days_away_per_trip: { label: "Days Away / Trip", step: 1 },
    max_monthly_hours: { label: "Max Monthly Hours", step: 1 },
    usa_wage_percentage: { label: "USA Wage % (e.g. 0.5 = 50%)", step: 0.01 },
  };

  async function loadSettings() {
    const settings = await Api.get("/api/settings");
    const container = document.getElementById("settings-form");
    container.innerHTML = Object.entries(SETTINGS_META).map(([key, meta]) => `
      <div><label>${meta.label}</label><input type="number" step="${meta.step}" id="setting-${key}" value="${settings[key]}"></div>
    `).join("");
  }

  document.getElementById("save-settings-btn").addEventListener("click", async () => {
    const payload = {};
    for (const key of Object.keys(SETTINGS_META)) {
      payload[key] = parseFloat(document.getElementById(`setting-${key}`).value);
    }
    await Api.put("/api/settings", payload);
    alert("Assumptions saved.");
  });

  loadClinics();
  loadRates();
  loadSettings();
})();
