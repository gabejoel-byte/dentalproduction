const Api = {
  async _req(method, url, body) {
    const opts = { method, headers: {} };
    if (body !== undefined) {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(body);
    }
    const res = await fetch(url, opts);
    if (!res.ok) {
      const text = await res.text();
      throw new Error(`${method} ${url} failed: ${res.status} ${text}`);
    }
    if (res.status === 204) return null;
    return res.json();
  },
  get(url) { return this._req("GET", url); },
  post(url, body) { return this._req("POST", url, body); },
  put(url, body) { return this._req("PUT", url, body); },
  del(url) { return this._req("DELETE", url); },
};

function qs(params) {
  const clean = Object.fromEntries(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== ""));
  const s = new URLSearchParams(clean).toString();
  return s ? `?${s}` : "";
}

function fmtMoney(v, currency = "₪") {
  if (v === null || v === undefined || isNaN(v)) return "–";
  return currency + Number(v).toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 0 });
}

function fmtMoneyUsd(v) {
  if (v === null || v === undefined || isNaN(v)) return "–";
  return "$" + Number(v).toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 0 });
}

function fmtNum(v, digits = 1) {
  if (v === null || v === undefined || isNaN(v)) return "–";
  return Number(v).toLocaleString(undefined, { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

function fmtDateWithDay(dateStr) {
  if (!dateStr) return "–";
  const [y, m, d] = dateStr.split("-").map(Number);
  const days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  const dayName = days[new Date(y, m - 1, d).getDay()];
  return `${dateStr} (${dayName})`;
}

function fmtMonth(monthStr) {
  if (!monthStr) return "–";
  const [y, m] = monthStr.split("-");
  const names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  return `${names[parseInt(m, 10) - 1]} ${y}`;
}

function currentMonthISO() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-01`;
}
