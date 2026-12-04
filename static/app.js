// DispatchBoard dashboard — vanilla JS, talks to the REST API in app.py.
const NEXT = { SCHEDULED: "PICKED_UP", PICKED_UP: "IN_TRANSIT", IN_TRANSIT: "DELIVERED" };

async function load() {
  const shipments = await (await fetch("/api/shipments")).json();
  const rows = document.getElementById("rows");
  document.getElementById("empty").hidden = shipments.length > 0;
  rows.innerHTML = shipments.map(s => `
    <tr class="${s.overdue ? "overdue" : ""}">
      <td>${s.id}</td>
      <td><span class="pill ${s.priority.toLowerCase()}">${s.priority}</span></td>
      <td>${s.origin} &rarr; ${s.destination}</td>
      <td>${new Date(s.pickup_by).toLocaleString()}${s.overdue ? " — OVERDUE" : ""}</td>
      <td>${s.status}</td>
      <td>${s.driver ?? "unassigned"}</td>
      <td>${NEXT[s.status]
        ? `<button onclick="advance(${s.id}, '${NEXT[s.status]}')">Mark ${NEXT[s.status].replace("_", " ")}</button>`
        : ""}</td>
    </tr>`).join("");
}

async function advance(id, status) {
  await fetch(`/api/shipments/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status }),
  });
  load();
}

load();
