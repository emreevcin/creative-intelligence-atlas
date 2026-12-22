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

function nameOf(id) {
  return id === -1 ? "Unassigned" : "Family " + String(id).padStart(2, "0");
}

function family(id, items, total) {
  const tile = node("button", undefined, "tile");
  tile.dataset.group = id;
  tile.setAttribute("aria-pressed", String(id === active));
  const caption = node("div", undefined, "caption");
  const percent = (100 * items.length) / total;
  const track = node("div", undefined, "track");
  const fill = node("span");
  fill.style.width = percent + "%";
  track.append(fill);
  const designs = by(items, "representative").size;
  caption.append(
    pair(node("strong", nameOf(id)), node("span", Math.round(percent) + "%")),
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
    get("families")
      .querySelector(`[data-group="${id}"]`)
      ?.focus({ preventScroll: true });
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
  if (first.motif)
    button.append(node("div", [first.motif, first.palette].join(" · ")));
  button.onclick = () => {
    get("tags").textContent = first.motif
      ? [first.source, first.motif, first.palette, first.movement].join(" · ")
      : "";
    get("title").textContent = first.studio + " / " + first.representative;
    get("frames").replaceChildren(
      ...frames.map((src, i) => image(src, "Frame " + (i + 1))),
    );
    get("history").textContent =
      nameOf(first.group) +
      " · Weeks starting " +
      items
        .map((item) => item.week)
        .sort()
        .join(", ");
    get("detail").showModal();
  };
  return button;
}

function drawProjection(designs, posters) {
  if (rows[0].umap_x === undefined) return;
  get("projection").hidden = false;
  const extent = (key) => {
    const values = rows.map((row) => row[key]);
    const min = Math.min(...values);
    const span = Math.max(...values) - min;
    return (value) => (span ? (value - min) / span : 0.5);
  };
  const x = extent("umap_x"),
    y = extent("umap_y");
  // Reserve positions for all designs so filtering never moves surviving points.
  const width = get("projection").clientWidth;
  const slots = [];
  for (let top = 18; top <= 402; top += 32) {
    for (let left = 18; left <= width - 18; left += 32)
      slots.push({ left, top });
  }
  const positions = new Map();
  for (const [key, [row]] of by(rows, "representative")) {
    const distance = (slot) =>
      Math.hypot(
        slot.left - (42 + (width - 84) * x(row.umap_x)),
        slot.top - (42 + 336 * (1 - y(row.umap_y))),
      );
    slots.sort((a, b) => distance(a) - distance(b));
    positions.set(key, slots.shift());
  }
  get("map").replaceChildren(
    ...designs.map(([row], i) => {
      const dot = node("button", row.group === -1 ? "–" : row.group, "point");
      dot.title = row.representative + " · " + nameOf(row.group);
      dot.setAttribute("aria-label", dot.title);
      dot.style.left = positions.get(row.representative).left + "px";
      dot.style.top = positions.get(row.representative).top + "px";
      dot.style.background =
        row.group === -1 ? "#555" : "hsl(" + row.group * 97 + " 58% 29%)";
      dot.onclick = () => posters[i].click();
      return dot;
    }),
  );
}

function render() {
  const filtered = rows.filter((row) =>
    ["format", "studio", "motif"].every(
      (key) => !get(key).value || get(key).value === row[key],
    ),
  );
  const families = [...by(filtered, "group")].sort(([a], [b]) => a - b);
  get("families").replaceChildren(
    ...families.map(([id, items]) => family(id, items, filtered.length)),
  );
  if (!families.some(([id]) => id === active)) active = null;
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
  get("heading").textContent = active ? nameOf(active) : "Creative library";
  get("count").textContent = designs.length + " designs";
  const posters = designs.map(poster);
  get("gallery").replaceChildren(...posters);
  drawProjection(designs, posters);
}

if (rows[0].motif) {
  get("motif").hidden = false;
  for (const name of by(rows, "motif").keys())
    get("motif").add(new Option(name, name));
}
for (const name of by(rows, "studio").keys())
  get("studio").add(new Option(name, name));
for (const key of ["studio", "format", "motif", "order"])
  get(key).onchange = render;
get("reset").onclick = () => {
  active = null;
  for (const key of ["studio", "format", "motif", "order"])
    get(key).selectedIndex = 0;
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

if (rows[0].umap_x !== undefined) window.addEventListener("resize", render);
