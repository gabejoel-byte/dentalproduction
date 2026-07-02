(function () {
  async function loadGoals() {
    const rows = await Api.get("/api/goal-items");
    const tbody = document.querySelector("#goals-table tbody");
    tbody.innerHTML = rows.map(r => `
      <tr>
        <td><input value="${r.category}" onchange="updateGoal(${r.id}, 'category', this.value)"></td>
        <td class="num"><input type="number" step="0.01" style="width:110px; text-align:right;" value="${r.amount}" onchange="updateGoal(${r.id}, 'amount', this.value)"></td>
        <td><button class="btn small danger" onclick="deleteGoal(${r.id})">Remove</button></td>
      </tr>
    `).join("");

    const summary = await Api.get(`/api/goal-items/summary?month=${currentMonthISO()}`);
    document.getElementById("goal-summary-tiles").innerHTML = [
      ["Gross Monthly Target", fmtMoney(summary.gross_target)],
      ["Daily Rate Needed (20 working days)", fmtMoney(summary.daily_rate_needed)],
      ["Actual Avg Hourly This Month", summary.actual_avg_hourly !== null ? fmtMoney(summary.actual_avg_hourly) : "–"],
      ["Difference", summary.difference !== null ? fmtMoney(summary.difference) : "–"],
    ].map(([label, value]) => `
      <div class="card stat-tile"><div class="label">${label}</div><div class="value">${value}</div></div>
    `).join("");
  }

  window.updateGoal = async function (id, field, value) {
    await Api.put(`/api/goal-items/${id}`, { [field]: field === "amount" ? parseFloat(value) : value });
    loadGoals();
  };
  window.deleteGoal = async function (id) {
    if (!confirm("Remove this category?")) return;
    await Api.del(`/api/goal-items/${id}`);
    loadGoals();
  };
  document.getElementById("add-goal-btn").addEventListener("click", async () => {
    await Api.post("/api/goal-items", { category: "New category", amount_type: "fixed", amount: 0 });
    loadGoals();
  });

  async function loadBudget() {
    const rows = await Api.get("/api/budget-items");
    const tbody = document.querySelector("#budget-table tbody");
    tbody.innerHTML = rows.map(r => `
      <tr>
        <td><input value="${r.label}" onchange="updateBudget(${r.id}, 'label', this.value)"></td>
        <td class="num"><input type="number" step="0.01" style="width:110px; text-align:right;" value="${r.amount}" onchange="updateBudget(${r.id}, 'amount', this.value)"></td>
        <td><button class="btn small danger" onclick="deleteBudget(${r.id})">Remove</button></td>
      </tr>
    `).join("");
    const total = rows.reduce((s, r) => s + r.amount, 0);
    document.getElementById("budget-total").textContent = fmtMoney(total);
  }

  window.updateBudget = async function (id, field, value) {
    await Api.put(`/api/budget-items/${id}`, { [field]: field === "amount" ? parseFloat(value) : value });
    loadBudget();
  };
  window.deleteBudget = async function (id) {
    if (!confirm("Remove this item?")) return;
    await Api.del(`/api/budget-items/${id}`);
    loadBudget();
  };
  document.getElementById("add-budget-btn").addEventListener("click", async () => {
    await Api.post("/api/budget-items", { label: "New item", amount: 0 });
    loadBudget();
  });

  loadGoals();
  loadBudget();
})();
