"use strict";

const TEXT = {
  fi: {
    title: "Suomen perhosten levinneisyyskartat",
    lead: "Kartat on arvioitu havainnoista tilastollisella mallilla, joka ottaa huomioon havaintoaktiviteetin alueellisen vaihtelun. Mitä tummempi vihreä, sitä todennäköisemmin laji löytyy hyvin tutkitusta ruudusta.",
    search: "Hae nimellä tai heimolla", sort: "Järjestys", byOrder: "Systemaattinen", byName: "Aakkosellinen",
    byRange: "Laajimmalle levinneet ensin", byLikeness: "Samannäköiset kartat vierekkäin",
    count: (n) => `${n} lajia`, none: "Yhtään lajia ei löytynyt. Kokeile lyhyempää hakua.", back: "Kaikki lajit",
    family: "Heimo", names: { fi: "Suomeksi", sv: "Ruotsiksi", en: "Englanniksi" }, also: "Myös nimellä",
    seen: "Havaittu", squares: (n) => (n === 1 ? "1 ruudussa" : `${n} ruudussa`),
    all: "Kaikki vuodet", even: "Parilliset vuodet", odd: "Parittomat vuodet",
    legend: "todennäköisyys, että laji on havaittu hyvin tutkitussa ruudussa",
    dots: "Pisteet ovat yllättävimpiä havaintoja: ruutuja, joissa malli ei odottanut lajia.",
    few: "Havaintoja on vähän, joten kartta on epävarma: yksikin uusi ruutu voi muuttaa sitä paljon.",
    raw: "Havaintoja on liian vähän mallille. Pisteet ovat kaikki ruudut, joissa laji on havaittu.",
    laji: "Laji Lajitietokeskuksessa", alike: "Samannäköisiä karttoja",
    hint: "Osoita ruutua niin näet todennäköisyyden.", square: "Ruutu", dot: "havaittu, vaikka ei odotettu",
    about: "Väri kertoo havaitsemisen todennäköisyydestä, ei lajin runsaudesta. Ruudut ovat 10 × 10 km (YKJ).",
    credits: (y, d, a) => `Havainnot vuosilta ${y}: ${a.finbif}, ladattu ${d}, ${a.cc}. Havainnot on koottu ruuduittain ja kartat laskettu niistä mallilla, joten kartat eivät ole Lajitietokeskuksen aineistoa sellaisenaan. Nimet: Lajitietokeskus ja ${a.wikidata}. Suomen ääriviiva: Tilastokeskus 2026, ${a.cc}. ${a.method}.`,
    groups: { all: "Kaikki", easy: "Kookkaat ja helpot", butterflies: "Päiväperhoset", owlets: "Yökköset", geometers: "Mittarit", others: "Muut suurperhoset", tortricoidea: "Kääriäiset", pyraloidea: "Koisat" },
    micros: "Mukana ovat lajit, jotka on havaittu vähintään kymmenessä ruudussa. Pohjoisessa hyvin tutkittuja ruutuja on näistä ryhmistä vain muutama, joten kartat ovat siellä epävarmoja.",
    elsewhere: (n) => `Muissa ryhmissä ${n} hakuun sopivaa lajia`,
    finbif: "Suomen Lajitietokeskus", method: "Menetelmä ja koodi",
  },
  sv: {
    title: "Utbredningskartor över Finlands fjärilar",
    lead: "Kartorna är uppskattade ur observationer med en statistisk modell som tar hänsyn till att olika områden är olika väl undersökta. Ju mörkare grönt, desto troligare är det att arten hittas i en väl undersökt ruta.",
    search: "Sök på namn eller familj", sort: "Ordning", byOrder: "Systematisk", byName: "Alfabetisk",
    byRange: "Mest spridda först", byLikeness: "Liknande kartor intill varandra",
    count: (n) => (n === 1 ? "1 art" : `${n} arter`), none: "Inga arter hittades. Pröva en kortare sökning.", back: "Alla arter",
    family: "Familj", names: { fi: "På finska", sv: "På svenska", en: "På engelska" }, also: "Även som",
    seen: "Observerad", squares: (n) => (n === 1 ? "i 1 ruta" : `i ${n} rutor`),
    all: "Alla år", even: "Jämna år", odd: "Udda år",
    legend: "sannolikheten att arten har observerats i en väl undersökt ruta",
    dots: "Prickarna är de mest överraskande observationerna: rutor där modellen inte väntade sig arten.",
    few: "Observationerna är få och kartan därför osäker: en enda ny ruta kan ändra den mycket.",
    raw: "Observationerna är för få för modellen. Prickarna är alla rutor där arten har observerats.",
    laji: "Arten hos Artdatacentret", alike: "Liknande kartor",
    hint: "Peka på en ruta för att se dess sannolikhet.", square: "Ruta", dot: "observerad, fast inte väntad",
    about: "Färgen visar sannolikheten för observation, inte artens talrikhet. Rutorna är 10 × 10 km (det finska enhetskoordinatsystemet, YKJ).",
    credits: (y, d, a) => `Observationer från åren ${y}: ${a.finbif}, nedladdade ${d}, ${a.cc}. Observationerna har sammanställts per ruta och kartorna beräknats ur dem med en modell, så kartorna är inte Artdatacentrets material som sådant. Namn: Artdatacentret och ${a.wikidata}. Finlands kontur: Statistikcentralen 2026, ${a.cc}. ${a.method}.`,
    groups: { all: "Alla", easy: "Stora och lätta", butterflies: "Dagfjärilar", owlets: "Nattflyn", geometers: "Mätare", others: "Övriga storfjärilar", tortricoidea: "Vecklare", pyraloidea: "Mott" },
    micros: "Här finns de arter som har observerats i minst tio rutor. I norr är bara några få rutor väl undersökta för dessa grupper, så där är kartorna osäkra.",
    elsewhere: (n) => `${n} träffar i andra grupper`,
    finbif: "Finlands Artdatacenter", method: "Metod och kod",
  },
  en: {
    title: "Distribution maps of Finnish butterflies and moths",
    lead: "The maps are estimated from observations with a statistical model that allows for some areas having been searched more than others. The darker the green, the more likely the species is to be found in a well-searched square.",
    search: "Search by name or family", sort: "Order", byOrder: "Systematic", byName: "Alphabetical",
    byRange: "Most widespread first", byLikeness: "Similar maps side by side",
    count: (n) => `${n} species`, none: "No species found. Try a shorter search.", back: "All species",
    family: "Family", names: { fi: "In Finnish", sv: "In Swedish", en: "In English" }, also: "Also as",
    seen: "Observed", squares: (n) => (n === 1 ? "in 1 square" : `in ${n} squares`),
    all: "All years", even: "Even years", odd: "Odd years",
    legend: "probability that the species has been recorded in a well-searched square",
    dots: "The dots are the most surprising observations: squares where the model did not expect the species.",
    few: "There are few observations, so the map is uncertain: a single new square can change it a lot.",
    raw: "There are too few observations for the model. The dots are all the squares where the species has been observed.",
    laji: "The species at FinBIF", alike: "Similar maps",
    hint: "Point at a square to see its probability.", square: "Square", dot: "observed, though not expected",
    about: "The colour shows the probability of being recorded, not abundance. The squares are 10 × 10 km (Finnish uniform grid, YKJ).",
    credits: (y, d, a) => `Observations from ${y}: ${a.finbif}, downloaded ${d}, ${a.cc}. They have been gathered by square and the maps computed from them with a model, so the maps are not FinBIF data as such. Names: FinBIF and ${a.wikidata}. Outline of Finland: Statistics Finland 2026, ${a.cc}. ${a.method}.`,
    groups: { all: "All", easy: "Large and easy", butterflies: "Butterflies", owlets: "Owlet moths", geometers: "Geometers", others: "Other macros", tortricoidea: "Tortricids", pyraloidea: "Pyralids" },
    micros: "These are the species observed in at least ten squares. In the north, only a few squares have been searched well for these groups, so the maps are uncertain there.",
    elsewhere: (n) => `${n} matching species in other groups`,
    finbif: "Finnish Biodiversity Information Facility", method: "Method and code",
  },
};
const LINKS = {
  finbif: "https://ror.org/01c0yey93",
  cc: "https://creativecommons.org/licenses/by/4.0/",
  wikidata: "https://www.wikidata.org/",
  method: "https://github.com/euxoa/species-maps",
};

const VERSION = new URL(document.currentScript.src).searchParams.get("v");

const $ = (id) => document.getElementById(id);
const fold = (s) => s.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "");
const link = (href, text) => `<a href="${href}">${text}</a>`;

let meta, fields, colours, outline, squareAt, lang, listed = [];
let year = "all", scrolled = 0, group;
const MICROS = ["tortricoidea", "pyraloidea"];

// Thumbnails are drawn when they first come near the screen.
const waiting = new WeakMap();
const nearby = new IntersectionObserver((entries) => {
  for (const { isIntersecting, target } of entries) {
    if (!isIntersecting) continue;
    nearby.unobserve(target);
    draw(target.firstChild, waiting.get(target), true);
  }
}, { rootMargin: "800px" });

// Drawing

function makeColours(gamma) {
  // As GREENS in draw.py.
  const stops = [[250, 250, 250], [48, 128, 48], [0, 64, 0]];
  return Array.from({ length: 256 }, (_, v) => {
    const t = 2 * (v / 255) ** gamma, i = Math.min(Math.floor(t), 1);
    return stops[i].map((a, k) => Math.round(a + (stops[i + 1][k] - a) * (t - i)));
  });
}

function draw(canvas, map, smooth) {
  const [e0, e1, n0, n1] = meta.extent, w = e1 - e0, h = n1 - n0;
  const c = canvas.getContext("2d"), scale = canvas.width / w;
  c.setTransform(1, 0, 0, 1, 0, 0);
  c.clearRect(0, 0, canvas.width, canvas.height);
  if (map.field !== null) {
    const small = new OffscreenCanvas(w, h), s = small.getContext("2d"), image = s.createImageData(w, h);
    const start = map.field * meta.squares.length;
    meta.squares.forEach(([e, n], i) => {
      image.data.set([...colours[fields[start + i]], 255], 4 * ((n1 - 1 - n) * w + e - e0));
    });
    s.putImageData(image, 0, 0);
    c.imageSmoothingEnabled = smooth;
    c.drawImage(small, 0, 0, canvas.width, canvas.height);
  }
  c.setTransform(scale, 0, 0, -scale, -e0 * scale, n1 * scale);
  c.lineWidth = (smooth ? 0.9 : 1.2) / scale;
  c.strokeStyle = smooth ? "#a3ada4" : "#8b978d";
  c.stroke(outline);
  c.fillStyle = "#00a000";
  const r = meta.dot_size[map.field === null ? 1 : 0] / 2;
  for (const [e, n] of map.dots) {
    c.beginPath();
    c.arc(e + 0.5, n + 0.5, r, 0, 7);
    c.fill();
  }
}

// Names

const common = (s) => s[lang] || s.name;
const capital = (x) => x[0].toUpperCase() + x.slice(1);
const familyName = (s) => meta.families[s.family][lang];

function relabel(tile, s) {
  tile.querySelector("b").textContent = s[lang] ? capital(s[lang]) : "";
  tile.querySelector("i").textContent = s.name;
}

function makeTile(s) {
  const a = document.createElement("a");
  a.className = "tile";
  a.href = `#${s.fit}`;
  a.innerHTML = '<canvas width="213" height="357" aria-hidden="true"></canvas><b></b><i></i>';
  waiting.set(a, s);
  nearby.observe(a);
  relabel(a, s);
  return a;
}

// The wall of maps

const SORTS = {
  order: () => 0,
  name: (a, b) => common(a).localeCompare(common(b), lang),
  mean: (a, b) => (b.mean ?? -1) - (a.mean ?? -1),
  place: (a, b) => (a.place ?? 1e9) - (b.place ?? 1e9),
};

const inGroup = (s, g) => g === "all" || s.groups.includes(g);

function showGroups() {
  $("groups").hidden = meta.groups.length < 2;
  $("groups").replaceChildren(...[...meta.groups, "all"].map((g) => {
    const b = document.createElement("button"), n = document.createElement("small");
    n.textContent = meta.species.filter((s) => inGroup(s, g)).length;
    b.append(`${TEXT[lang].groups[g]} `, n);
    b.setAttribute("aria-pressed", g === group);
    b.onclick = () => { group = g; showWall(); $("groups").querySelector("[aria-pressed=true]").focus(); };
    return b;
  }));
}

function showWall() {
  const words = fold($("search").value).split(/\s+/).filter(Boolean), sort = $("sort").value;
  const found = meta.species.filter((s) => words.every((w) => s.text.includes(w)));
  listed = found.filter((s) => inGroup(s, group)).sort(SORTS[sort]);
  showGroups();
  $("remark").textContent = MICROS.includes(group) ? TEXT[lang].micros : "";
  $("elsewhere").hidden = !words.length || found.length === listed.length;
  $("elsewhere").textContent = TEXT[lang].elsewhere(found.length - listed.length);
  $("count").textContent = TEXT[lang].count(listed.length);
  const parts = [];
  let family, grid;
  for (const s of listed) {
    if (!grid || (sort === "order" && s.family !== family)) {
      family = s.family;
      if (sort === "order") {
        const h = document.createElement("h2");
        h.className = "family";
        h.innerHTML = familyName(s) ? `${capital(familyName(s))} <i>${family}</i>` : family;
        parts.push(h);
      }
      parts.push((grid = document.createElement("div")));
      grid.className = "grid";
    }
    grid.append(s.tile);
  }
  if (!listed.length) {
    parts.push(document.createElement("p"));
    parts[0].className = "none";
    parts[0].textContent = TEXT[lang].none;
  }
  $("maps").replaceChildren(...parts);
}

// One species

const current = () => meta.species.find((s) => s.fit === decodeURIComponent(location.hash.slice(1)));
const shown = (s) => (year === "all" ? s : s.years[year]);

function alike(s, g) {
  // The six maps of the group with the smallest squared difference of shades, relative to how dark the two maps are:
  // otherwise all nearly white maps would be alike.
  if (s.field === null) return [];
  const k = meta.squares.length, shade = Float32Array.from({ length: 256 }, (_, v) => (v / 255) ** meta.gamma);
  const difference = (o) => {
    let ab = 0, aa = 1e-9, bb = 1e-9;
    for (let i = 0, p = s.field * k, q = o.field * k; i < k; i++) {
      const a = shade[fields[p + i]], b = shade[fields[q + i]];
      ab += a * b;
      aa += a * a;
      bb += b * b;
    }
    return (aa + bb - 2 * ab) / Math.sqrt(aa * bb);
  };
  return meta.species
    .filter((o) => o !== s && o.field !== null && inGroup(o, g))
    .map((o) => [difference(o), o])
    .sort((a, b) => a[0] - b[0])
    .slice(0, 6)
    .map((x) => x[1]);
}

function drawLarge(s) {
  const canvas = $("map"), width = canvas.clientWidth * devicePixelRatio;
  canvas.width = Math.round(width);
  canvas.height = Math.round((width * 119) / 71);
  draw(canvas, shown(s), false);
}

function showSpecies(s) {
  const t = TEXT[lang], map = shown(s);
  $("common").textContent = capital(common(s));
  $("common").style.fontStyle = s[lang] ? "" : "italic";
  $("latin").textContent = s[lang] ? s.name : "";
  const facts = [[t.family, [familyName(s), s.family].filter(Boolean).join(", ")]];
  for (const l of ["fi", "sv", "en"]) if (l !== lang && s[l]) facts.push([t.names[l], s[l]]);
  if (s.also.length) facts.push([t.also, `<i>${s.also.join(", ")}</i>`]);
  facts.push([t.seen, t.squares(map.seen)]);
  $("facts").innerHTML = facts.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("");
  $("years").replaceChildren(
    ...(s.years ? ["all", ...Object.keys(s.years)] : []).map((y) => {
      const b = document.createElement("button");
      b.textContent = t[y];
      b.setAttribute("aria-pressed", y === year);
      b.onclick = () => { year = y; showSpecies(s); $("years").querySelector("[aria-pressed=true]").focus(); };
      return b;
    }),
  );
  const fitted = map.field !== null;
  $("legend").hidden = !fitted;
  $("note").textContent = !fitted
    ? t.raw
    : [map.seen <= meta.few && t.few, map.dots.length && t.dots].filter(Boolean).join(" ");
  $("laji").href = `https://laji.fi/${{ fi: "", sv: "sv/", en: "en/" }[lang]}taxon/${s.mx}`;
  const g = inGroup(s, group) ? group : "all", similar = alike(s, g);
  $("alikes").hidden = !similar.length;
  $("alikes").firstElementChild.textContent = g === "all" ? t.alike : `${t.alike}: ${t.groups[g].toLowerCase()}`;
  $("alikes").lastElementChild.replaceChildren(...similar.map(makeTile));
  $("readout").textContent = fitted ? t.hint : "";
  $("map").setAttribute("aria-label", common(s));
  const i = listed.indexOf(s);
  for (const [id, other, sign] of [["prev", listed[i - 1], "← "], ["next", i < 0 ? null : listed[i + 1], " →"]]) {
    $(id).hidden = !other;
    if (!other) continue;
    $(id).href = `#${other.fit}`;
    $(id).textContent = id === "prev" ? sign + common(other) : common(other) + sign;
  }
  drawLarge(s);
}

function readSquare(event) {
  const s = current();
  if (!s) return;
  const map = shown(s), box = $("map").getBoundingClientRect(), [e0, e1, n0, n1] = meta.extent;
  const e = e0 + Math.floor(((event.clientX - box.left) / box.width) * (e1 - e0));
  const n = n1 - 1 - Math.floor(((event.clientY - box.top) / box.height) * (n1 - n0));
  const i = squareAt.get(`${n}:${e}`), t = TEXT[lang];
  if (map.field === null) return;
  if (i === undefined) { $("readout").textContent = t.hint; return; }
  const p = (fields[map.field * meta.squares.length + i] / 255) * 100;
  const dot = map.dots.some((d) => d[0] === e && d[1] === n) ? `, ${t.dot}` : "";
  $("readout").textContent = `${t.square} ${n}:${e}: ${p < 1 ? "< 1" : Math.round(p)} %${dot}`;
}

// Page

function show() {
  const s = current(), wasWall = !$("wall").hidden;
  if (s && wasWall) scrolled = scrollY;
  $("wall").hidden = !!s;
  $("species").hidden = !s;
  document.title = s ? `${capital(common(s))} – ${TEXT[lang].title}` : TEXT[lang].title;
  if (s) showSpecies(s);
  else if (!wasWall) scrollTo(0, scrolled);
}

function setLanguage(l) {
  lang = l;
  try { localStorage.setItem("lang", l); } catch {}
  document.documentElement.lang = l;
  const t = TEXT[l];
  for (const x of document.querySelectorAll("[data-t]")) x.textContent = t[x.dataset.t];
  for (const b of document.querySelectorAll("[data-lang]")) b.setAttribute("aria-pressed", b.dataset.lang === l);
  $("search").placeholder = t.search;
  $("search").setAttribute("aria-label", t.search);
  const date = new Date(meta.downloaded).toLocaleDateString({ fi: "fi-FI", sv: "sv-FI", en: "en-GB" }[l]);
  $("credits").innerHTML = t.credits(meta.years.join("–"), date, {
    finbif: link(LINKS.finbif, t.finbif), cc: link(LINKS.cc, "CC BY 4.0"),
    wikidata: link(LINKS.wikidata, "Wikidata"), method: link(LINKS.method, t.method),
  });
  for (const s of meta.species) relabel(s.tile, s);
  showWall();
  show();
}

function firstLanguage() {
  let saved;
  try { saved = localStorage.getItem("lang"); } catch {}
  return [saved, ...navigator.languages.map((l) => l.slice(0, 2)), "en"].find((l) => l in TEXT);
}

async function load(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r;
}

async function start() {
  const unzip = (r) => new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  const [m, f] = await Promise.all([load(`meta.json?v=${VERSION}`).then((r) => r.json()), load(`fields.gz?v=${VERSION}`).then(unzip)]);
  if (m.version !== VERSION) {
    // The page is an old one from the browser's cache. Get the new one, but try only once for each version.
    if (sessionStorage.getItem("tried") === m.version) throw new Error("old version, please reload");
    sessionStorage.setItem("tried", m.version);
    await fetch(location.pathname, { cache: "reload" });
    location.reload();
    return;
  }
  meta = m;
  fields = new Uint8Array(f);
  // Each byte is the difference from the square before, within a map.
  for (let i = 0; i < fields.length; i++) if (i % meta.squares.length) fields[i] += fields[i - 1];
  colours = makeColours(meta.gamma);
  outline = new Path2D();
  for (const ring of meta.border) ring.forEach(([e, n], i) => (i ? outline.lineTo(e, n) : outline.moveTo(e, n)));
  squareAt = new Map(meta.squares.map(([e, n], i) => [`${n}:${e}`, i]));
  $("legend").firstChild.style.background =
    `linear-gradient(to right, ${Array.from({ length: 18 }, (_, i) => `rgb(${colours[i * 15]})`)})`;
  lang = firstLanguage();
  for (const s of meta.species) {
    s.text = fold([s.name, s.fi, s.sv, s.en, ...s.also, s.family, ...Object.values(meta.families[s.family])].join(" "));
    s.tile = makeTile(s);
  }
  for (const b of document.querySelectorAll("[data-lang]")) b.onclick = () => setLanguage(b.dataset.lang);
  $("search").oninput = $("sort").onchange = showWall;
  group = (current()?.groups ?? meta.groups)[0] ?? "all";
  $("elsewhere").onclick = () => { group = "all"; showWall(); };
  $("map").onpointermove = $("map").onpointerdown = readSquare;
  addEventListener("hashchange", () => { year = "all"; show(); if (current()) scrollTo(0, 0); });
  addEventListener("resize", () => current() && drawLarge(current()));
  addEventListener("keydown", (event) => {
    if (!current() || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === "Escape") location.hash = "";
    const a = $({ ArrowLeft: "prev", ArrowRight: "next" }[event.key]);
    if (a && !a.hidden) a.click();
  });
  setLanguage(lang);
}

start().catch((e) => {
  $("maps").textContent = `Karttoja ei voitu ladata. The maps could not be loaded. (${e.message})`;
});
