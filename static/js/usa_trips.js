(function () {
  let settings = {};
  const modal = document.getElementById("modal");
  const form = document.getElementById("trip-form");

  const FIELD_IDS = {
    house_reimbursement: "trip-house-reimb", house_cost: "trip-house-cost",
    health_insurance: "trip-health", gas_reimbursement: "trip-gas-reimb",
    gas_cost: "trip-gas-cost", flight: "trip-flight", bag_fee: "trip-bag",
    lab: "trip-lab", adjustments: "trip-adjustments",
    check1: "trip-check1", check2: "trip-check2", check3: "trip-check3",
  };

  function updatePreview() {
    let total = 0;
    for (const id of Object.values(FIELD_IDS)) {
      total += parseFloat(document.getElementById(id).value) || 0;
    }
    const gross = parseFloat(document.getElementById("trip-gross").value) || 0;
    const days = parseInt(document.getElementById("trip-days").value, 10) || 0;
    const wage = gross * (settings.usa_wage_percentage || 0.5);
    const daily = days ? total / days : null;

    document.getElementById("pv-total").textContent = fmtMoneyUsd(total);
    document.getElementById("pv-wage").textContent = fmtMoneyUsd(wage);
    document.getElementById("pv-daily").textContent = daily !== null ? fmtMoneyUsd(daily) : "–";
  }

  ["trip-gross", "trip-days", ...Object.values(FIELD_IDS)].forEach(id => {
    document.getElementById(id).addEventListener("input", updatePreview);
  });

  function openModal(trip) {
    document.getElementById("modal-title").textContent = trip ? "Edit Trip" : "Add Trip";
    document.getElementById("trip-id").value = trip ? trip.id : "";
    document.getElementById("trip-month").value = trip ? trip.trip_month.slice(0, 7) : "";
    document.getElementById("trip-label").value = trip ? (trip.trip_label || "") : "";
    document.getElementById("trip-days").value = trip ? trip.trip_days : 5;
    document.getElementById("trip-gross").value = trip ? trip.gross_production : "";
    for (const [field, id] of Object.entries(FIELD_IDS)) {
      document.getElementById(id).value = trip ? trip[field] : 0;
    }
    document.getElementById("trip-notes").value = trip ? (trip.notes || "") : "";
    document.getElementById("delete-btn").classList.toggle("hidden", !trip);
    modal.classList.remove("hidden");
    updatePreview();
  }

  function closeModal() { modal.classList.add("hidden"); }

  document.getElementById("add-btn").addEventListener("click", () => openModal(null));
  document.getElementById("cancel-btn").addEventListener("click", closeModal);

  document.getElementById("delete-btn").addEventListener("click", async () => {
    const id = document.getElementById("trip-id").value;
    if (!id || !confirm("Delete this trip?")) return;
    await Api.del(`/api/usa-trips/${id}`);
    closeModal();
    loadTrips();
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("trip-id").value;
    const payload = {
      trip_month: document.getElementById("trip-month").value + "-01",
      trip_label: document.getElementById("trip-label").value || null,
      trip_days: parseInt(document.getElementById("trip-days").value, 10) || 5,
      gross_production: parseFloat(document.getElementById("trip-gross").value) || 0,
      notes: document.getElementById("trip-notes").value || null,
    };
    for (const [field, id2] of Object.entries(FIELD_IDS)) {
      payload[field] = parseFloat(document.getElementById(id2).value) || 0;
    }
    if (id) {
      await Api.put(`/api/usa-trips/${id}`, payload);
    } else {
      await Api.post("/api/usa-trips", payload);
    }
    closeModal();
    loadTrips();
  });

  async function loadTrips() {
    const rows = await Api.get("/api/usa-trips");
    const tbody = document.querySelector("#trips-table tbody");
    if (rows.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" class="empty-state">No trips recorded yet</td></tr>`;
      return;
    }
    tbody.innerHTML = rows.map(r => `
      <tr>
        <td>${fmtMonth(r.trip_month.slice(0, 7))}${r.trip_label ? ` — ${r.trip_label}` : ""}</td>
        <td class="num">${fmtMoneyUsd(r.gross_production)}</td>
        <td class="num">${fmtMoneyUsd(r.wage)}</td>
        <td class="num">${fmtMoneyUsd(r.total)}</td>
        <td class="num">${r.trip_days}</td>
        <td class="num">${r.daily_average !== null ? fmtMoneyUsd(r.daily_average) : "–"}</td>
        <td><button class="btn small secondary" onclick='editTrip(${r.id})'>Edit</button></td>
      </tr>
    `).join("");
    window._tripsCache = Object.fromEntries(rows.map(r => [r.id, r]));
  }

  window.editTrip = function (id) { openModal(window._tripsCache[id]); };

  async function init() {
    settings = await Api.get("/api/settings");
    loadTrips();
  }

  init();
})();
