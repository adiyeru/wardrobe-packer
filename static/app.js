"use strict";

const options = JSON.parse(document.getElementById("options").textContent);
const $ = (selector, parent = document) => parent.querySelector(selector);
const form = $("#form"), places = $("#places"), daysBox = $("#days"), planBox = $("#plan");
let planId = null;
let isExample = false;
let dayRows = [];

// ---------- small helpers ----------

function make(tag, properties = {}, ...children) {
  const element = Object.assign(document.createElement(tag), properties);
  element.append(...children);
  return element;
}

function show(name) {
  say("");
  $("#start").hidden = name !== "start";
  form.hidden = name !== "form";
  planBox.hidden = name !== "plan";
  window.scrollTo(0, 0);
}

function say(text) {
  $("#status").textContent = text;
  clearTimeout(say.timer);
  if (text) say.timer = setTimeout(() => { $("#status").textContent = ""; }, 6000);
}

function showProblems(list) {
  const box = $("#problems");
  box.hidden = !list.length;
  box.replaceChildren(make("ul", {}, ...list.map((text) => make("li", { textContent: text }))));
  if (list.length) box.scrollIntoView({ block: "center" });
}

async function call(url, body) {
  showProblems([]);
  let answer;
  try {
    answer = await fetch(url, body && {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
  } catch {
    showProblems(["The app does not answer. Check that it is still running in the terminal."]);
    return null;
  }
  const data = await answer.json().catch(() => null);
  if (answer.ok && data) return data;
  showProblems(data?.problems || ["Something went wrong. The terminal shows the details."]);
  return null;
}

async function busy(button, text, work) {
  const before = button.textContent;
  button.disabled = true;
  button.textContent = text;
  try { await work(); } finally { button.disabled = false; button.textContent = before; }
}

// ---------- the form ----------

function addPlace(data = {}) {
  if (places.children.length >= options.maxPlaces) {
    showProblems([`Up to ${options.maxPlaces} places in one trip.`]);
    return;
  }
  const box = make("div", { className: "place" });
  box.place = data.place ? { ...data } : null;

  const name = make("input", { type: "text", value: data.label || data.place || "", autocomplete: "off", placeholder: "City or town" });
  const list = make("ul", { hidden: true });
  const found = make("span", { className: "found" });
  let timer, last = 0;
  name.addEventListener("input", () => {
    box.place = null;
    found.textContent = "";
    clearTimeout(timer);
    timer = setTimeout(async () => {
      const ticket = ++last;
      if (name.value.trim().length < 2) { list.hidden = true; return; }
      const data = await call(`/api/places?name=${encodeURIComponent(name.value.trim())}`);
      if (!data || ticket !== last) return;
      found.textContent = data.places.length ? "Choose a place from the list" : "No place with this name was found";
      list.replaceChildren(...data.places.map((place) => {
        const button = make("button", { type: "button", textContent: place.label });
        button.addEventListener("click", () => {
          box.place = { place: place.name, label: place.label, latitude: place.latitude, longitude: place.longitude };
          name.value = place.label;
          found.textContent = "";
          list.hidden = true;
          changed();
        });
        return make("li", {}, button);
      }));
      list.hidden = !data.places.length;
    }, 350);
  });

  const previous = places.lastElementChild;
  const start = make("input", { type: "date", className: "start", value: data.start || (previous ? $(".end", previous).value : "") });
  const end = make("input", { type: "date", className: "end", value: data.end || "" });
  start.addEventListener("change", () => { end.min = start.value; if (end.value && end.value < start.value) end.value = start.value; });
  const travel = make("select", { className: "travel" }, ...options.travel.map(([key, label]) => new Option(label, key)));
  travel.value = data.travel || "plane";

  const find = make("div", { className: "find" }, make("label", {}, "Place", name), found, list);
  box.append(make("div", { className: "place-head" }, find, make("label", {}, "Arrive", start),
    make("label", {}, "Leave", end), make("label", {}, "Getting there", travel)));
  box.append(make("div", { className: "groups" }, ...options.groups.map(makeGroup)));
  if (previous) {
    const remove = make("button", { type: "button", className: "quiet remove", textContent: "Remove this place" });
    remove.addEventListener("click", () => { box.remove(); changed(); });
    box.append(remove);
  }
  places.append(box);
  tick(box, data.activities || {});
}

function makeGroup(group) {
  const rows = group.options.map(([key, label]) => {
    const check = make("input", { type: "checkbox", value: key, className: "activity-check" });
    const row = make("div", { className: "option" }, make("label", {}, check, label));
    if (group.kind === "day" || group.kind === "evening") {
      const unit = group.kind === "day" ? "days" : "evenings";
      const count = make("input", { type: "number", min: 1, max: 21, value: 1, hidden: true, title: `How many ${unit}` });
      count.setAttribute("aria-label", `${label}: how many ${unit}`);
      check.addEventListener("change", () => { count.hidden = !check.checked; });
      row.append(count);
    }
    return row;
  });
  return make("div", {}, make("h3", { textContent: group.title }), ...rows);
}

function tick(box, activities) {
  for (const check of box.querySelectorAll(".activity-check")) {
    const count = $("input[type=number]", check.closest(".option"));
    check.checked = check.value in activities;
    if (count) {
      count.hidden = !check.checked;
      count.value = activities[check.value] || 1;
    }
  }
}

function readForm() {
  const segments = [...places.children].map((box) => {
    const activities = {};
    for (const check of box.querySelectorAll(".activity-check:checked")) {
      activities[check.value] = Number($("input[type=number]", check.closest(".option"))?.value || 1);
    }
    return { ...(box.place || { place: $("input[type=text]", box).value }), start: $(".start", box).value,
      end: $(".end", box).value, travel: $(".travel", box).value, activities };
  });
  const fields = form.elements;
  const picked = (id) => [...document.querySelectorAll(`#${id} input:checked`)].map((input) => input.value);
  const days = Object.fromEntries(dayRows.map((row) => [row.date, { daytime: row.daytime.value, evening: row.evening.value }]));
  return {
    example: isExample, wardrobe: $("#wardrobe").value, segments, days: dayRows.length ? days : null,
    cold: fields.cold.checked, hot: fields.hot.checked, walking: fields.walking.value, style: fields.style.value,
    color: fields.color.value, laundry: fields.laundry.value, spare: fields.spare.checked, bag: fields.bag.value,
    must_pack: picked("must_pack"), leave_home: picked("leave_home"),
  };
}

function fillForm(trip) {
  isExample = Boolean(trip.example);
  places.replaceChildren();
  (trip.segments?.length ? trip.segments : [{}]).forEach(addPlace);
  const fields = form.elements;
  for (const name of ["cold", "hot", "spare"]) fields[name].checked = Boolean(trip[name]);
  fields.walking.value = trip.walking || "hours";
  fields.style.value = trip.style || "balanced";
  fields.color.value = trip.color || "little";
  fields.laundry.value = trip.laundry || "";
  fields.bag.value = trip.bag || "trolley";
  for (const id of ["must_pack", "leave_home"]) {
    for (const input of document.querySelectorAll(`#${id} input`)) input.checked = (trip[id] || []).includes(input.value);
  }
  $("#type").value = "own";
  countNames();
  clearDays();
}

// A change of places, dates or activities makes the day-by-day table out of date.
function changed() { clearDays(); }

function clearDays() {
  dayRows = [];
  daysBox.replaceChildren();
}

async function suggestDays() {
  const data = await call("/api/days", { ...readForm(), days: null });
  if (!data) return;
  const label = (key) => ({ city: "City day", free: "Free evening" }[key] || options.labels[key]);
  const choose = (keys, value, name) => {
    const select = make("select", {}, ...keys.map((key) => new Option(label(key), key)));
    select.value = value;
    select.setAttribute("aria-label", name);
    return select;
  };
  dayRows = data.days.map((day) => ({ ...day,
    daytime: choose(day.daytimes, day.daytime, `Daytime on ${day.label}`),
    evening: choose(day.evenings, day.evening, `Evening on ${day.label}`) }));
  const head = make("tr", {}, ...["Day", "Weather", "Daytime", "Evening"].map((text) => make("th", { textContent: text, scope: "col" })));
  const rows = dayRows.map((day) => make("tr", {}, make("td", { textContent: day.label }), make("td", { textContent: day.weather }),
    make("td", {}, day.daytime), make("td", {}, day.evening)));
  daysBox.replaceChildren(
    ...data.notes.map((note) => make("p", { className: "note", textContent: note })),
    make("div", { className: "scroll" }, make("table", {}, make("thead", {}, head), make("tbody", {}, ...rows))));
}

async function loadNames() {
  const data = await call(`/api/wardrobe/${$("#wardrobe").value}`);
  for (const id of ["must_pack", "leave_home"]) {
    $(`#${id}`).replaceChildren(...(data?.items || []).map((name) =>
      make("label", { className: "check" }, make("input", { type: "checkbox", value: name }), name)));
  }
  countNames();
  return Boolean(data);
}

function countNames() {
  for (const [id, target] of [["must_pack", "#must-count"], ["leave_home", "#leave-count"]]) {
    const count = document.querySelectorAll(`#${id} input:checked`).length;
    $(target).textContent = count ? `(${count})` : "";
  }
}

// ---------- the plan ----------

let currentDay = 0;

function showDay(index) {
  const days = planBox.querySelectorAll(".day");
  if (!days.length) return;
  currentDay = Math.min(Math.max(index, 0), days.length - 1);
  days.forEach((day, number) => { day.hidden = number !== currentDay; });
  $(".day-number", planBox).textContent = currentDay + 1;
  const [back, forward] = planBox.querySelectorAll(".day-nav .arrow");
  back.disabled = currentDay === 0;
  forward.disabled = currentDay === days.length - 1;
}

function moveDay(button) {
  showDay(currentDay + Number(button.dataset.step));
  const head = $(".days-head", planBox);
  if (head.getBoundingClientRect().top < 0) head.scrollIntoView({ block: "start" });
}

function showPlan(data) {
  planId = data.id;
  planBox.innerHTML = data.html; // made by the server, which escapes every name
  showDay(currentDay);
  const packed = readPacked();
  for (const box of planBox.querySelectorAll("[data-pack]")) box.checked = packed.includes(box.dataset.pack);
}

function readPacked() {
  try { return JSON.parse(localStorage.getItem("packed")) || []; } catch { return []; }
}

function savePacked() {
  const names = [...planBox.querySelectorAll("[data-pack]:checked")].map((box) => box.dataset.pack);
  try { localStorage.setItem("packed", JSON.stringify(names)); } catch { /* the list still works without saving */ }
}

async function plan(button) {
  let done = false;
  await busy(button, "Planning...", async () => {
    const data = await call("/api/plan", readForm());
    if (!data) return;
    done = true;
    try { localStorage.removeItem("packed"); } catch { /* nothing was saved */ }
    currentDay = 0;
    showPlan(data);
    show("plan");
  });
  return done;
}

async function swapOutfit(button) {
  const { number } = button.dataset, top = button.getBoundingClientRect().top;
  const index = [...planBox.querySelectorAll("[data-action=swap]")].indexOf(button);
  const data = await call("/api/swap", { id: planId, number: Number(number) });
  if (!data) return;
  showPlan(data);
  say(data.message);
  const again = planBox.querySelectorAll("[data-action=swap]")[index];
  if (again) { // stay at the same outfit
    window.scrollBy(0, again.getBoundingClientRect().top - top);
    again.focus({ preventScroll: true });
  }
}

// ---------- clicks ----------

function toggleHelp(open) {
  const box = $("#help");
  box.hidden = open === undefined ? !box.hidden : !open;
  $("[data-action=help]").setAttribute("aria-expanded", String(!box.hidden));
  if (!box.hidden) box.scrollIntoView({ block: "nearest" });
}

const actions = {
  help: () => toggleHelp(),
  day: moveDay,
  new: () => { showProblems([]); fillForm({}); show("form"); },
  edit: () => show("form"),
  "add-place": () => { addPlace(); changed(); },
  days: (button) => busy(button, "Looking at the weather...", suggestDays),
  swap: swapOutfit,
  example: (button) => openTrip("example", button),
  last: (button) => openTrip("last", button),
};

async function openTrip(name, button) {
  const trip = await call(`/api/trip/${name}`);
  if (!trip) return;
  if (trip.wardrobe && trip.wardrobe !== $("#wardrobe").value) {
    $("#wardrobe").value = trip.wardrobe;
    await loadNames();
  }
  fillForm(trip);
  // the example goes straight to its plan, without showing the form on the way
  if (name !== "example" || !(await plan(button))) show("form");
}

async function uploadWardrobe(event) {
  event.preventDefault();
  const files = event.target.elements.files;
  const notes = $("#upload-notes");
  notes.replaceChildren();
  if (!files.files.length) {
    showProblems(["Choose your wardrobe table (.csv) first, and its photos if you have them."]);
    return;
  }
  const body = new FormData(event.target);
  await busy($("button[type=submit]", event.target), "Uploading...", async () => {
    showProblems([]);
    let answer;
    try {
      answer = await fetch("/api/upload", { method: "POST", body });
    } catch {
      showProblems(["The app does not answer. Check that it is still running in the terminal."]);
      return;
    }
    const data = await answer.json().catch(() => null);
    if (!answer.ok || !data) {
      showProblems(data?.problems || ["The upload did not work. The terminal shows the details."]);
      return;
    }
    notes.replaceChildren(...data.notes.map((text) => make("li", { textContent: text })));
    files.value = "";
    $("#wardrobe").value = "my";
    await loadNames();
    say("Your wardrobe is ready. Plan a trip to use it.");
  });
}

document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-action]");
  if (button) actions[button.dataset.action](button);
});
form.addEventListener("submit", (event) => { event.preventDefault(); plan($("button[type=submit]", form)); });
$("#upload").addEventListener("submit", uploadWardrobe);
places.addEventListener("change", changed);
planBox.addEventListener("change", savePacked);
form.addEventListener("change", (event) => { if (event.target.closest(".names")) countNames(); });
$("#type").append(...options.types.map((type) => new Option(type.label, type.key)));
$("#type").addEventListener("change", () => {
  const type = options.types.find((found) => found.key === $("#type").value);
  for (const box of places.children) tick(box, type.activities);
  changed();
});
document.addEventListener("keydown", (event) => {  // left and right arrow keys move between days
  if (planBox.hidden || event.target.closest("input, select, textarea")) return;
  if (event.key === "ArrowLeft" || event.key === "ArrowRight") showDay(currentDay + (event.key === "ArrowRight" ? 1 : -1));
});
$("#wardrobe").addEventListener("change", async () => {
  const works = await loadNames();
  if (!works && $("#wardrobe").value === "my") toggleHelp(true);  // no file yet: show how to add one
  if (works && !planBox.hidden) plan($("[data-action=edit]"));
});
loadNames();
$("#type").value = "own";
