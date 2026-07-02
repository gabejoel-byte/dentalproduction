(function () {
  function renderDetail(r) {
    document.getElementById("no-rate-warning").classList.toggle("hidden", r.has_exchange_rate);
    const tiles = [
      ["USA Income (USD)", fmtMoneyUsd(r.usa_total_usd)],
      ["USA Income (NIS)", fmtMoney(r.usa_income_nis)],
      ["Israel Wage Total", fmtMoney(r.israel_wage_total)],
      ["Israel Avg Hourly Wage", fmtMoney(r.israel_avg_hourly_wage)],
      ["Missed Hours (trip assumption)", fmtNum(r.missed_hours, 0)],
      ["Opportunity Cost", fmtMoney(r.opportunity_cost)],
      ["Actual Profit After Opp. Cost", fmtMoney(r.actual_profit_after_opp_cost)],
      ["Hours-Equivalent of Profit", r.hours_equivalent !== null ? fmtNum(r.hours_equivalent) : "–"],
      ["Actual Israel Hours Worked", fmtNum(r.actual_israel_hours)],
      ["Max Monthly Hours (assumption)", fmtNum(r.max_monthly_hours, 0)],
      ["Difference vs Max", fmtNum(r.difference_vs_max)],
      ["Additional Profit if Maxed", fmtMoney(r.additional_profit_if_maxed)],
      ["Total Theoretical Profit (NIS)", fmtMoney(r.total_theoretical_profit_nis)],
      ["Total Theoretical Profit (USD)", r.total_theoretical_profit_usd !== null ? fmtMoneyUsd(r.total_theoretical_profit_usd) : "–"],
      ["Prorated Annual Value (USD)", r.prorated_annual_value !== null ? fmtMoneyUsd(r.prorated_annual_value) : "–"],
      ["Hourly Rate Needed (combined)", r.hourly_rate_needed !== null ? fmtMoney(r.hourly_rate_needed) : "–"],
    ];
    document.getElementById("result-area").innerHTML = `
      <div class="card-grid">
        ${tiles.map(([label, value]) => `
          <div class="card stat-tile"><div class="label">${label}</div><div class="value">${value}</div></div>
        `).join("")}
      </div>
    `;
  }

  async function loadMonth() {
    const month = document.getElementById("f-month").value;
    if (!month) return;
    const r = await Api.get(`/api/reports/opportunity-cost?month=${month}-01`);
    renderDetail(r);
  }

  async function loadAll() {
    const rows = await Api.get("/api/reports/opportunity-cost");
    const tbody = document.querySelector("#all-months-table tbody");
    if (rows.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" class="empty-state">No USA trips recorded yet</td></tr>`;
      return;
    }
    tbody.innerHTML = rows.map(r => `
      <tr>
        <td>${fmtMonth(r.month.slice(0, 7))}</td>
        <td class="num">${fmtMoneyUsd(r.usa_total_usd)}</td>
        <td class="num">${r.has_exchange_rate ? fmtMoney(r.usa_income_nis) : "no rate set"}</td>
        <td class="num">${fmtMoney(r.opportunity_cost)}</td>
        <td class="num">${r.has_exchange_rate ? fmtMoney(r.actual_profit_after_opp_cost) : "–"}</td>
      </tr>
    `).join("");
  }

  document.getElementById("load-btn").addEventListener("click", loadMonth);

  async function init() {
    document.getElementById("f-month").value = currentMonthISO().slice(0, 7);
    loadMonth();
    loadAll();
  }

  init();
})();
