(function () {
  let chart = null;
  let periodType = "month";
  let currentMonth = currentMonthISO(); // 'YYYY-MM-01'
  let currentYear = new Date().getFullYear();
  let customFrom = null;
  let customTo = null;

  function addMonthsISO(monthStr, n) {
    const [y, m] = monthStr.split("-").map(Number);
    const total = (m - 1) + n;
    const year = y + Math.floor(total / 12);
    const month = ((total % 12) + 12) % 12 + 1;
    return `${year}-${String(month).padStart(2, "0")}-01`;
  }

  function monthEndISO(monthStr) {
    const [y, m] = monthStr.split("-").map(Number);
    const lastDay = new Date(y, m, 0).getDate();
    return `${y}-${String(m).padStart(2, "0")}-${String(lastDay).padStart(2, "0")}`;
  }

  function todayISO() {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  }

  function currentRange() {
    if (periodType === "month") {
      return { date_from: currentMonth, date_to: monthEndISO(currentMonth), label: fmtMonth(currentMonth.slice(0, 7)) };
    }
    if (periodType === "year") {
      const today = todayISO();
      const isCurrentYear = currentYear === new Date().getFullYear();
      const date_to = isCurrentYear ? today : `${currentYear}-12-31`;
      return {
        date_from: `${currentYear}-01-01`,
        date_to,
        label: isCurrentYear ? `${currentYear} (Year to Date)` : `${currentYear} (Full Year)`,
      };
    }
    // custom
    return { date_from: customFrom, date_to: customTo, label: customFrom && customTo ? `${customFrom} → ${customTo}` : "Pick a range" };
  }

  function updateNavVisibility() {
    document.getElementById("nav-controls").classList.toggle("hidden", periodType === "custom");
    document.getElementById("custom-controls").classList.toggle("hidden", periodType !== "custom");
  }

  document.getElementById("period-type").addEventListener("change", (e) => {
    periodType = e.target.value;
    updateNavVisibility();
    if (periodType === "custom" && (!customFrom || !customTo)) {
      customFrom = currentMonth;
      customTo = monthEndISO(currentMonth);
      document.getElementById("custom-from").value = customFrom;
      document.getElementById("custom-to").value = customTo;
    }
    load();
  });

  document.getElementById("prev-btn").addEventListener("click", () => {
    if (periodType === "month") currentMonth = addMonthsISO(currentMonth, -1);
    else if (periodType === "year") currentYear -= 1;
    load();
  });

  document.getElementById("next-btn").addEventListener("click", () => {
    if (periodType === "month") currentMonth = addMonthsISO(currentMonth, 1);
    else if (periodType === "year") currentYear += 1;
    load();
  });

  document.getElementById("custom-apply").addEventListener("click", () => {
    customFrom = document.getElementById("custom-from").value;
    customTo = document.getElementById("custom-to").value;
    load();
  });

  async function load() {
    const range = currentRange();
    document.getElementById("period-label").textContent = range.label;
    if (periodType === "custom" && (!range.date_from || !range.date_to)) return;

    let trendFrom, trendTo, trendTitle;
    if (periodType === "month") {
      trendFrom = addMonthsISO(range.date_from, -5);
      trendTo = range.date_to;
      trendTitle = "6-month trend";
    } else {
      trendFrom = range.date_from;
      trendTo = range.date_to;
      trendTitle = periodType === "year" ? `Monthly trend, ${currentYear}` : "Monthly trend for selected range";
    }
    document.getElementById("trend-title").textContent = trendTitle;

    const data = await Api.get("/api/reports/dashboard" + qs({
      date_from: range.date_from, date_to: range.date_to, trend_from: trendFrom, trend_to: trendTo,
    }));

    const hours = data.israel_totals.hours;
    const avgHourly = hours ? data.israel_totals.wage / hours : null;
    const avgDaily = data.israel_totals.days_worked ? data.israel_totals.wage / data.israel_totals.days_worked : null;

    const tiles = [
      { label: "Israel Gross Production", value: fmtMoney(data.israel_totals.gross_production) },
      { label: "Israel Wage", value: fmtMoney(data.israel_totals.wage) },
      { label: "Israel Hours Worked", value: fmtNum(hours), sub: avgHourly !== null ? `avg ${fmtMoney(avgHourly)}/hr` : "" },
      { label: "Israel Daily Average", value: avgDaily !== null ? fmtMoney(avgDaily) : "–", sub: `${data.israel_totals.days_worked} days worked` },
      { label: "USA Trips", value: data.usa.trip_count, sub: fmtMoneyUsd(data.usa.wage) + " wage" },
      { label: "Combined Wage (Israel + USA)", value: fmtMoney(data.combined_wage) },
    ];
    document.getElementById("stat-tiles").innerHTML = tiles.map(t => `
      <div class="card stat-tile">
        <div class="label">${t.label}</div>
        <div class="value">${t.value}</div>
        ${t.sub ? `<div class="sub">${t.sub}</div>` : ""}
      </div>
    `).join("");

    const tbody = document.querySelector("#clinic-table tbody");
    if (data.per_clinic.every(r => r.days_worked === 0)) {
      tbody.innerHTML = `<tr><td colspan="8" class="empty-state">No entries in this period</td></tr>`;
    } else {
      tbody.innerHTML = data.per_clinic.map(r => `
        <tr>
          <td>${r.clinic_name}</td>
          <td class="num">${fmtMoney(r.gross_production)}</td>
          <td class="num">${fmtMoney(r.wage)}</td>
          <td class="num">${fmtNum(r.total_hours)}</td>
          <td class="num">${r.hourly_rate !== null ? fmtMoney(r.hourly_rate) : "–"}</td>
          <td class="num">${r.days_worked}</td>
          <td class="num">${r.daily_avg_wage !== null ? fmtMoney(r.daily_avg_wage) : "–"}</td>
          <td class="num">${r.daily_avg_production !== null ? fmtMoney(r.daily_avg_production) : "–"}</td>
        </tr>
      `).join("");
    }

    const ctx = document.getElementById("trend-chart");
    if (chart) chart.destroy();
    chart = new Chart(ctx, {
      type: "line",
      data: {
        labels: data.trend.map(t => fmtMonth(t.month)),
        datasets: [
          { label: "Gross Production (₪)", data: data.trend.map(t => t.gross_production), borderColor: "#2f6f4f", backgroundColor: "rgba(47,111,79,0.1)", tension: 0.25 },
          { label: "Wage (₪)", data: data.trend.map(t => t.wage), borderColor: "#a5760f", backgroundColor: "rgba(165,118,15,0.1)", tension: 0.25 },
        ],
      },
      options: { responsive: true, plugins: { legend: { position: "bottom" } } },
    });
  }

  updateNavVisibility();
  load();
})();
