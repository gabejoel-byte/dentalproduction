(function () {
  function currentFilters() {
    return {
      date_from: document.getElementById("f-date-from").value,
      date_to: document.getElementById("f-date-to").value,
      clinic_id: document.getElementById("f-clinic").value,
    };
  }

  async function load() {
    const rows = await Api.get("/api/reports/monthly" + qs(currentFilters()));
    const tbody = document.querySelector("#report-table tbody");
    if (rows.length === 0) {
      tbody.innerHTML = `<tr><td colspan="8" class="empty-state">No data for this range</td></tr>`;
    } else {
      tbody.innerHTML = rows.map(r => `
        <tr>
          <td>${fmtMonth(r.month.slice(0, 7))}</td>
          <td>${r.clinic_name}</td>
          <td class="num">${fmtMoney(r.gross_production)}</td>
          <td class="num">${fmtMoney(r.net_production)}</td>
          <td class="num">${fmtMoney(r.wage)}</td>
          <td class="num">${fmtNum(r.total_hours)}</td>
          <td class="num">${r.days_worked}</td>
          <td class="num">${r.hourly_rate !== null ? fmtMoney(r.hourly_rate) : "–"}</td>
        </tr>
      `).join("");
    }
    document.getElementById("export-link").href = "/api/reports/export/monthly.csv" + qs(currentFilters());
  }

  document.getElementById("apply-filters").addEventListener("click", load);

  async function init() {
    const clinics = await Api.get("/api/clinics?active=1");
    const sel = document.getElementById("f-clinic");
    clinics.forEach(c => { sel.innerHTML += `<option value="${c.id}">${c.name}</option>`; });
    load();
  }

  init();
})();
