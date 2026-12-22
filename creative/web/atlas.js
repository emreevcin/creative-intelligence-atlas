"use strict";
const get = (id) => document.getElementById(id);
const { rows, art } = JSON.parse(get("data").textContent);
let active = null;
let selection = rows;

function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}

function image(src, alt = "") {
  const el = node("img");
  el.src = src;
  el.alt = alt;
  return el;
}

function by(records, field) {
  const groups = new Map();
  for (const row of records) {
    const key = row[field];
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(row);
  }
  return groups;
}

function pair(left, right) {
  const line = node("div", undefined, "bar");
  line.append(left, right);
  return line;
}

function family(id, items, total) {
  const tile = node("button", undefined, "tile");
  tile.setAttribute("aria-pressed", String(id === active));
  const caption = node("div", undefined, "caption");
  const percent = (100 * items.length) / total;
  const track = node("div", undefined, "track");
  const fill = node("span");
  fill.style.width = percent + "%";
  track.append(fill);
  const designs = by(items, "representative").size;
  caption.append(
    pair(
      node("strong", "Family 0" + id),
      node("span", Math.round(percent) + "%"),
    ),
    track,
    node(
      "div",
      items.length + " placements · " + designs + " designs",
      "muted",
    ),
  );
  tile.append(image(art[items[0].representative][0]), caption);
  tile.onclick = () => {
    active = active === id ? null : id;
    render();
    get("families").children[id - 1].focus({ preventScroll: true });
  };
  return tile;
}

function poster(items) {
  const first = items[0];
  const frames = art[first.representative];
  const button = node("button", undefined, "poster");
  button.append(
    image(frames[0]),
    pair(node("span", first.studio), node("small", first.format)),
    node(
      "div",
      first.representative + " · " + items.length + " placements",
      "muted",
    ),
  );
  button.onclick = () => {
    get("title").textContent = first.studio + " / " + first.representative;
    get("frames").replaceChildren(
      ...frames.map((src, i) => image(src, "Frame " + (i + 1))),
    );
    get("history").textContent =
      "Family 0" +
      first.group +
      " · Weeks starting " +
      items
        .map((item) => item.week)
        .sort()
        .join(", ");
    get("detail").showModal();
  };
  return button;
}

function render() {
  const filtered = rows.filter((row) =>
    ["format", "studio"].every(
      (key) => !get(key).value || get(key).value === row[key],
    ),
  );
  const families = [...by(filtered, "group")].sort(([a], [b]) => a - b);
  get("families").replaceChildren(
    ...families.map(([id, items]) => family(id, items, filtered.length)),
  );
  selection = active
    ? filtered.filter((row) => row.group === active)
    : filtered;
  const designs = [...by(selection, "representative").values()];
  const earliest = (items) => items.map((item) => item.week).sort()[0];
  designs.sort((a, b) =>
    get("order").selectedIndex === 0
      ? b.length - a.length
      : earliest(a).localeCompare(earliest(b)),
  );
  get("summary").textContent =
    filtered.length +
    " placements across " +
    by(filtered, "representative").size +
    " designs. Select a family to explore its posters.";
  get("heading").textContent = active
    ? "Family 0" + active
    : "Creative library";
  get("count").textContent = designs.length + " designs";
  get("gallery").replaceChildren(...designs.map(poster));
}

for (const name of by(rows, "studio").keys())
  get("studio").add(new Option(name, name));
for (const key of ["studio", "format", "order"]) get(key).onchange = render;
get("reset").onclick = () => {
  active = null;
  for (const key of ["studio", "format", "order"]) get(key).selectedIndex = 0;
  render();
};
get("export").onclick = () => {
  const fields = Object.keys(rows[0]);
  const quote = (value) => '"' + String(value).replaceAll('"', '""') + '"';
  const lines = selection.map((row) =>
    fields.map((key) => quote(row[key])).join(","),
  );
  const link = node("a");
  link.download = "placements.csv";
  link.href = URL.createObjectURL(
    new Blob([[fields.join(","), ...lines].join("\r\n")], {
      type: "text/csv;charset=utf-8",
    }),
  );
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};
render();
