"use strict";
const main = document.getElementById("main");
const nav = document.getElementById("nav");
const message = document.getElementById("message");
const ZONE = "Africa/Accra"; // same as TIME_ZONE on the server (UTC+0)
let token = localStorage.getItem("token");
let me = null;
let view = null;

// Builds DOM nodes. Text is always inserted as text, never as HTML.
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key in node) node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

function say(text, error = false) {
  message.textContent = text;
  message.className = error ? "error" : "";
  message.hidden = !text;
  if (text) message.scrollIntoView({ block: "nearest" });
}

function errorText(data) {
  if (!data) return "Something went wrong. Try again.";
  if (typeof data === "string") return data;
  if (Array.isArray(data)) return data.map(errorText).join(" ");
  return Object.entries(data).map(([k, v]) =>
    (["detail", "non_field_errors"].includes(k) ? "" : k.replace("_", " ") + ": ") + errorText(v)).join(" ");
}

async function api(path, body) {
  const headers = {};
  if (token) headers.Authorization = "Token " + token;
  if (body) headers["Content-Type"] = "application/json";
  const res = await fetch(path, { method: body ? "POST" : "GET", headers, body: body && JSON.stringify(body) });
  const data = await res.json().catch(() => null);
  if (res.status === 401) { signOut(); throw new Error("Please sign in again."); }
  if (!res.ok) throw new Error(errorText(data));
  return data;
}

// Runs an action once, shows its error, and blocks double submits.
async function run(button, action) {
  say("");
  if (button) button.disabled = true;
  try { await action(); }
  catch (e) { say(e.message, true); }
  finally { if (button) button.disabled = false; }
}

function field(label, name, props = {}) {
  return el("label", {}, label, el("input", { name, required: true, ...props }));
}

function select(label, name, options) {
  return el("label", {}, label,
    el("select", { name, required: true }, options.map(([value, text]) => el("option", { value }, text))));
}

function form(submit, fields, action) {
  const button = el("button", { type: "submit" }, submit);
  const node = el("form", {
    onsubmit: (e) => {
      e.preventDefault();
      run(button, () => action(Object.fromEntries(new FormData(node)), node));
    },
  }, fields, el("div", {}, button));
  return node;
}

const card = (title, ...body) => el("section", { className: "card" }, el("h2", {}, title), body);
const list = (items, empty) => items.length
  ? el("ul", { className: "list" }, items) : el("p", { className: "muted" }, empty);
const money = (n) => "GH₵ " + Number(n).toFixed(2);
const when = (iso) => new Date(iso).toLocaleString("en-GB",
  { timeZone: ZONE, weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const startField = () => field("Date and time (Ghana)", "start",
  { type: "datetime-local", min: new Date().toISOString().slice(0, 16) });
const booking = (data) => ({ ...data, start: data.start + "Z" });

const LABELS = { confirmed: "Confirm", rejected: "Reject", cancelled: "Cancel", completed: "Complete" };
const NEXT = { pending: ["confirmed", "rejected", "cancelled"], confirmed: ["completed", "cancelled"] };

function appointmentRow(a, title, allowed) {
  const actions = (NEXT[a.status] || []).filter((s) => allowed.includes(s)).map((status) =>
    el("button", {
      type: "button",
      className: status === "confirmed" || status === "completed" ? "" : "plain",
      onclick: (e) => run(e.target, async () => {
        await api(`/api/appointments/${a.id}/status`, { status });
        await show(view);
      }),
    }, LABELS[status]));
  return el("li", {},
    el("div", {}, el("strong", {}, title),
      el("div", { className: "muted" }, `${when(a.start)} · ${a.service_name} with ${a.staff_name} · ${money(a.price)}`)),
    el("div", { className: "actions" }, el("span", { className: "status " + a.status }, a.status), actions));
}

function authScreen(mode = "login") {
  nav.replaceChildren();
  const signup = mode !== "login";
  const owner = mode === "owner";
  const link = (text, to) => el("button", { type: "button", className: "plain", onclick: () => { say(""); authScreen(to); } }, text);
  const fields = [
    field("Username", "username", { autocomplete: "username", maxLength: 150 }),
    field("Password", "password", { type: "password", autocomplete: signup ? "new-password" : "current-password",
      minLength: signup ? 8 : 1 }),
    owner && field("Business name", "business_name", { maxLength: 120 }),
    owner && field("Type of business", "category", { maxLength: 60, placeholder: "Salon, barber, tailor…" }),
  ];
  main.replaceChildren(el("div", { className: "narrow" },
    el("h1", {}, owner ? "Register your business" : signup ? "Create your account" : "Sign in"),
    el("p", { className: "muted" }, "Bookings and client records for small service businesses in Ghana."),
    el("section", { className: "card" },
      form(signup ? "Create account" : "Sign in", fields, async (data) => {
        if (signup) await api("/api/register", data);
        token = (await api("/api/login", { username: data.username, password: data.password })).token;
        localStorage.setItem("token", token);
        await start();
      })),
    el("div", { className: "actions card" },
      mode !== "login" && link("Sign in", "login"),
      mode !== "client" && link("Sign up to book", "client"),
      mode !== "owner" && link("Register a business", "owner"))));
}

function signOut() {
  token = me = view = null;
  localStorage.removeItem("token");
  authScreen();
}

const views = {
  async book() {
    const businesses = await api("/api/businesses");
    const details = el("div");
    const picker = select("Business", "business", [["", "Choose a business"],
      ...businesses.map((b) => [b.id, b.category ? `${b.name} (${b.category})` : b.name])]);
    picker.querySelector("select").addEventListener("change", (e) => run(null, async () => {
      const id = e.target.value;
      details.replaceChildren();
      if (!id) return;
      const c = await api(`/api/businesses/${id}/catalogue`);
      if (e.target.value !== id) return;
      if (!c.services.length) {
        details.replaceChildren(el("p", { className: "muted" }, "This business has no services yet."));
        return;
      }
      details.replaceChildren(form("Request booking", [
        select("Service", "service", c.services.map((s) => [s.id, `${s.name} · ${money(s.price)} · ${s.minutes} min`])),
        select("With", "staff", c.staff.map((s) => [s.id, s.user__username])),
        startField(),
      ], async (data) => {
        await api(`/api/businesses/${id}/book`, booking(data));
        await show("mine");
        say("Booking requested. The business will confirm it.");
      }));
    }));
    return [el("h1", {}, "Book a service"),
      el("section", { className: "card" },
        businesses.length ? [picker, el("p"), details]
          : el("p", { className: "muted" }, "No businesses have registered yet."))];
  },

  async mine() {
    const rows = await api("/api/my-appointments");
    return [el("h1", {}, "My bookings"),
      el("section", { className: "card" },
        list(rows.map((a) => appointmentRow(a, a.business_name, ["cancelled"])), "You have no bookings yet."))];
  },

  async business(membership) {
    const base = `/api/businesses/${membership.business}`;
    const owner = membership.role === "owner";
    const [appointments, clients, services, catalogue] = await Promise.all(
      ["appointments", "clients", "services", "catalogue"].map((p) => api(`${base}/${p}`)));
    const add = (path, done) => async (data) => {
      await api(`${base}/${path}`, data);
      await show(view);
      say(done);
    };
    const active = services.filter((s) => s.active);
    return [
      el("h1", {}, membership.name),
      el("p", { className: "muted" }, owner ? "You own this business." : "You work here. You see your own appointments."),
      card("Appointments",
        list(appointments.map((a) => appointmentRow(a, a.client_name, Object.keys(LABELS))), "No appointments yet.")),
      card("Book for a client", clients.length && active.length
        ? form("Book appointment", el("div", { className: "row" },
          select("Client", "client", clients.map((c) => [c.id, c.name])),
          select("Service", "service", active.map((s) => [s.id, s.name])),
          select("Staff", "staff", catalogue.staff.map((s) => [s.id, s.user__username])),
          startField()), (data) => add("appointments", "Appointment booked.")(booking(data)))
        : el("p", { className: "muted" }, "Add a service and a client first.")),
      card("Services",
        list(services.map((s) => el("li", {}, el("strong", {}, s.name),
          el("span", { className: "muted" }, `${money(s.price)} · ${s.minutes} min`))), "No services yet."),
        owner && form("Add service", el("div", { className: "row" },
          field("Service name", "name", { maxLength: 120 }),
          field("Price (GH₵)", "price", { type: "number", min: 0, step: "0.01" }),
          field("Minutes", "minutes", { type: "number", min: 1, step: 1 })), add("services", "Service added."))),
      card("Clients",
        list(clients.map((c) => el("li", {}, el("div", {}, el("strong", {}, c.name),
          c.notes && el("div", { className: "muted" }, c.notes)),
          el("span", { className: "muted" }, c.phone))), "No clients yet."),
        form("Add client", el("div", { className: "row" },
          field("Name", "name", { maxLength: 120 }),
          field("Phone", "phone", { type: "tel", maxLength: 30, required: false }),
          field("Notes", "notes", { required: false })), add("clients", "Client added."))),
      owner && card("Staff",
        list(catalogue.staff.map((s) => el("li", {}, s.user__username)), ""),
        el("p", { className: "muted" }, "Your staff sign up first, then you add them by username."),
        form("Add staff member", field("Username", "username"), add("staff", "Staff member added."))),
    ];
  },
};

async function show(name) {
  view = name;
  const membership = me.memberships.find((m) => "business-" + m.business === name);
  const tabs = [...me.memberships.map((m) => ["business-" + m.business, m.name]),
    ["book", "Book a service"], ["mine", "My bookings"]];
  nav.replaceChildren(...tabs.map(([key, text]) =>
    el("button", { type: "button", className: "plain", ariaCurrent: key === name ? "page" : "false",
      onclick: () => run(null, () => show(key)) }, text)),
  el("button", { type: "button", className: "plain", onclick: () => { say(""); signOut(); } }, "Sign out"));
  const content = membership ? await views.business(membership) : await views[name]();
  if (view === name && me) main.replaceChildren(...content.filter(Boolean));
}

async function start() {
  me = await api("/api/me");
  await show(me.memberships.length ? "business-" + me.memberships[0].business : "book");
}

if (token) run(null, start);
else authScreen();
