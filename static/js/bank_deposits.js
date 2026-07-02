(function () {
  function currentFilters() {
    return {
      date_from: document.getElementById("f-date-from").value,
      date_to: document.getElementById("f-date-to").value,
      clinic_id: document.getElementById("f-clinic").value,
    };
  }

  function discrepancyBadge(d) {
    if (d === null || d === undefined) return "";
    if (Math.abs(d) < 1) return `<span class="badge positive">match</span>`;
    const cls = d < 0 ? "negative" : "neutral";
    return `<span class="badge ${cls}">${fmtMoney(d)}</span>`;
  }

  async function load() {
    const rows = await Api.get("/api/reports/bank-reconciliation" + qs(currentFilters()));
    const tbody = document.querySelector("#deposits-table tbody");
    if (rows.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" class="empty-state">No data for this range</td></tr>`;
      return;
    }
    tbody.innerHTML = rows.map((r, i) => `
      <tr>
        <td>${fmtMonth(r.month.slice(0, 7))}</td>
        <td>${r.clinic_name}</td>
        <td class="num">${fmtMoney(r.calculated_wage)}</td>
        <td class="num"><input type="number" step="0.01" style="width:110px; text-align:right;" id="deposit-${i}" value="${r.deposit_amount !== null ? r.deposit_amount : ""}"></td>
        <td class="num">${discrepancyBadge(r.discrepancy)}</td>
        <td><button class="btn small secondary" onclick="saveDeposit(${i})">Save</button></td>
      </tr>
    `).join("");
    window._depositRows = rows;
  }

  window.saveDeposit = async function (i) {
    const r = window._depositRows[i];
    const value = document.getElementById(`deposit-${i}`).value;
    if (value === "") return;
    await Api.put("/api/bank-deposits", { clinic_id: r.clinic_id, month: r.month, amount: parseFloat(value) });
    load();
  };

  document.getElementById("apply-filters").addEventListener("click", load);

  async function init() {
    const clinics = await Api.get("/api/clinics?active=1");
    const sel = document.getElementById("f-clinic");
    clinics.forEach(c => { sel.innerHTML += `<option value="${c.id}">${c.name}</option>`; });
    load();
  }

  init();
})();
