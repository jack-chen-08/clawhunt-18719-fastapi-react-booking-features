const BASE = "/api";

async function request(path, options) {
  const res = await fetch(BASE + path, options);
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    const err = (body && body.error) || {};
    const error = new Error(err.message || "request failed");
    error.code = err.code || "http_" + res.status;
    error.status = res.status;
    throw error;
  }
  return body;
}

export const listPets = (params = {}) => request("/pets?" + new URLSearchParams(params).toString());

export const listVets = () => request("/vets");

export const listItems = () => request("/items");

export const listAppointments = (params = {}) =>
  request("/appointments?" + new URLSearchParams(params).toString());

export const getAppointment = (id) => request("/appointments/" + id).then((r) => r.data);

export const createAppointment = (payload) =>
  request("/appointments", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }).then((r) => r.data);

export const rescheduleAppointment = (id, payload) =>
  request("/appointments/" + id, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }).then((r) => r.data);
