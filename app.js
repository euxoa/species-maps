"use strict";

const TEXT = {
  fi: {
    title: "Suomen perhosten levinneisyyskartat",
    lead: "Missä perhoset elävät nyt ja mikä on muuttunut 1990-luvulta? Kartat on arvioitu havainnoista tilastollisella mallilla, joka ottaa huomioon havaintoaktiviteetin alueittaisen ja vuosittaisen vaihtelun. Mitä tummempi ruutu, sitä todennäköisemmin laji löytyy, jos sitä etsitään kunnolla. Vihreä on uutta 1990-luvun jälkeen, vaaleanpunainen hävinnyttä.",
    search: "Hae nimellä tai heimolla", sort: "Järjestys", byOrder: "Systemaattinen", byName: "Aakkosellinen",
    byRange: "Laajimmalle levinneet ensin", byLikeness: "Samannäköiset kartat vierekkäin",
    count: (n) => `${n} lajia`, none: "Yhtään lajia ei löytynyt. Kokeile lyhyempää hakua.", back: "Kaikki lajit",
    family: "Heimo", names: { fi: "Suomeksi", sv: "Ruotsiksi", en: "Englanniksi" }, also: "Myös nimellä",
    seen: "Havaittu", squares: (n) => (n === 1 ? "1 ruudussa" : `${n} ruudussa`),
    all: "Kaikki vuodet", even: "Parilliset vuodet", odd: "Parittomat vuodet",
    legend: "todennäköisyys lajin löytymiselle hyvin tutkitusta ruudusta",
    dots: "Merkit ovat viime vuosien yllättävimpiä havaintoja: ruutuja, joista malli ei odottanut lajia.",
    marks: ["havaittu vähintään kolmena vuonna vuodesta 2015", "harvemmin"],
    few: "Havaintoja on vähän, joten kartta on epävarma (yksikin uusi ruutu voi muuttaa sitä paljon).",
    raw: "Havaintoja on liian vähän mallintamiseen. Yksittäiset havainnot on merkitty kartalle.",
    byGrowth: "Eniten yleistyneet ensin", byDecline: "Eniten vähentyneet ensin",
    view: "Kartalla", views: { both: "Nyt ja muutos", now: "Vain nykytila", change: "Vain muutos" },
    old: "ollut jo 1990-luvulla", gained: "uutta", lost: "hävinnyttä", present: "nykytila",
    time: "Ajankohta", play: "Näytä muutos ajassa", between: (y, z) => `${z.toLocaleString("fi")} ruudussa, niistä ${y.toLocaleString("fi")} vuodesta 2021`,
    range: "Levinneisyys", clear: (a, b) => `1990-luvulla noin ${a} ruutua, nyt noin ${b}`, unclear: (b) => `noin ${b} ruutua, ei selvää muutosta koko maassa`,
    assumed: "Laji on vakioitujen aineistojen ulkopuolella; muutokset ovat vertailukelpoisia muiden vastaavien lajien kanssa, mutta absoluuttinen muutos on epävarma.",
    mixed: "Päiväperhosten ja useimpien suurperhosten vaihtelut on kalibroitu seuranta-aineistoilla. Muista lajeista, lähinnä pikkuperhosista, sellaisia ei ole, ja näitä lajeja voi verrata keskenään, mutta absoluuttinen muutos on epävarma, samoin vertailu vakioituihin lajiryhmiin.",
    faint: "Epävarmempi muutos näytetään haaleammalla värillä.", unsure: "muutos epävarma",
    still: "Havaintoja on liian vähän muutoksen näyttämiseen.",
    split: (x) => `Muutosta ei näytetä, koska laji on erotettu lajista <i>${x}</i> vasta 2010-luvulla.`,
    with: (x) => `Mukana ovat myös lajin <i>${x}</i> havainnot, koska lajit on erotettu toisistaan vasta 2010-luvulla.`,
    laji: "Laji Lajitietokeskuksessa", alike: "Samannäköisiä karttoja",
    hint: "Osoita ruutua nähdäksesi todennäköisyyden.", square: "Ruutu", dot: "havaittu, vaikka ei odotettu",
    about: "Väri kertoo havaitsemisen todennäköisyydestä, ei lajin runsaudesta. Ruudut ovat 10 × 10 km (YKJ).",
    credits: (y, d, a) => `Havainnot vuosilta ${y}: ${a.finbif}, ladattu ${d}, ${a.cc}. Havainnot on koottu ruuduittain ja kartat laskettu niistä matemaattisesti, joten kartat eivät ole Lajitietokeskuksen aineistoa sellaisenaan. Nimet: Lajitietokeskus ja ${a.wikidata}. Suomen ääriviiva: Tilastokeskus 2026, ${a.cc}. ${a.method}, ${a.version}.`,
    groups: { all: "Kaikki", easy: "Kookkaat ja helpot", butterflies: "Päiväperhoset", owlets: "Yökköset", geometers: "Mittarit", others: "Muut suurperhoset", tortricoidea: "Kääriäiset", pyraloidea: "Koisat", gelechioidea: "Keulakoit ym.", micros: "Muut pikkuperhoset", twoyear: "Kaksivuotiset" },
    micros: "Mukana ovat lajit, jotka on havaittu vähintään kymmenessä ruudussa. Pohjoisessa hyvin tutkittuja ruutuja on näistä ryhmistä vain muutama, joten kartat ovat siellä epävarmoja. Pikkuperhosten seuranta-aineistoa ei ole, joten muutokset on kalibroitu olettamalla useimpien lajien levinneisyyden säilyneen ennallaan.",
    twoyear: "Näitä lajeja havaitaan joka toinen vuosi selvästi enemmän, ainakin jossain päin Suomea. Lajit on poimittu tilastollisella mallilla. Useimmilla syy lienee kaksivuotinen kehitys (tai loiset), mutta kaikkien elinkiertoa ei tunneta. Lajin sivulla on kartat erikseen parillisille ja parittomille vuosille.",
    elsewhere: (n) => `Muissa ryhmissä ${n} hakuun sopivaa lajia`,
    finbif: "Suomen Lajitietokeskus", method: "Menetelmä ja koodi", version: "versio",
  },
  sv: {
    title: "Utbredningskartor över Finlands fjärilar",
    lead: "Var lever fjärilarna nu, och vad har ändrats sedan 1990-talet? Kartorna är uppskattade ur observationer med en statistisk modell som tar hänsyn till att olika områden och år är olika väl undersökta. Ju mörkare ruta, desto troligare är det att arten hittas när man letar ordentligt. Grönt är nytt sedan 1990-talet, rosa är försvunnet.",
    search: "Sök på namn eller familj", sort: "Ordning", byOrder: "Systematisk", byName: "Alfabetisk",
    byRange: "Mest spridda först", byLikeness: "Liknande kartor intill varandra",
    count: (n) => (n === 1 ? "1 art" : `${n} arter`), none: "Inga arter hittades. Pröva en kortare sökning.", back: "Alla arter",
    family: "Familj", names: { fi: "På finska", sv: "På svenska", en: "På engelska" }, also: "Även som",
    seen: "Observerad", squares: (n) => (n === 1 ? "i 1 ruta" : `i ${n} rutor`),
    all: "Alla år", even: "Jämna år", odd: "Udda år",
    legend: "sannolikheten att arten hittas i en väl undersökt ruta",
    dots: "Markeringarna är de senaste årens mest överraskande observationer: rutor där modellen inte väntade sig arten.",
    marks: ["observerad under minst tre år sedan 2015", "färre år"],
    few: "Observationerna är få och kartan därför osäker: en enda ny ruta kan ändra den mycket.",
    raw: "Observationerna är för få för modellen. Markeringarna är alla rutor där arten har observerats.",
    byGrowth: "Mest ökande först", byDecline: "Mest minskande först",
    view: "På kartan", views: { both: "Nu och förändring", now: "Bara nuläget", change: "Bara förändringen" },
    old: "fanns redan på 1990-talet", gained: "nytt", lost: "försvunnet", present: "nuläge",
    time: "Tidpunkt", play: "Visa förändringen över tid", between: (y, z) => `i ${z.toLocaleString("sv")} rutor, av dem ${y.toLocaleString("sv")} sedan 2021`,
    range: "Utbredning", clear: (a, b) => `omkring ${a} rutor på 1990-talet, nu omkring ${b}`, unclear: (b) => `omkring ${b} rutor, ingen klar förändring i hela landet`,
    assumed: "Arten omfattas inte av någon systematisk uppföljning, så förändringens nivå bygger på antagandet att de flesta sådana arter inte har förändrats.",
    mixed: "Nivån på förändringarna hos dagfjärilar och de flesta storfjärilar bygger på systematisk uppföljning. För övriga arter, mest småfjärilar, finns ingen sådan, och förändringarna har uppskattats med antagandet att de flesta inte har förändrats. Ordningen mellan de två grupperna är därför bara ungefärlig.",
    faint: "Förändringen bleknar ju osäkrare den är.", unsure: "osäker förändring",
    still: "Observationerna är för få för att visa förändring.",
    split: (x) => `Förändring visas inte, eftersom arten har skilts från <i>${x}</i> först på 2010-talet.`,
    with: (x) => `Här ingår också observationerna av <i>${x}</i>, eftersom arterna har skilts åt först på 2010-talet.`,
    laji: "Arten hos Artdatacentret", alike: "Liknande kartor",
    hint: "Peka på en ruta för att se dess sannolikhet.", square: "Ruta", dot: "observerad, fast inte väntad",
    about: "Färgen visar sannolikheten för observation, inte artens talrikhet. Rutorna är 10 × 10 km (det finska enhetskoordinatsystemet, YKJ).",
    credits: (y, d, a) => `Observationer från åren ${y}: ${a.finbif}, nedladdade ${d}, ${a.cc}. Observationerna har sammanställts per ruta och kartorna beräknats ur dem med en modell, så kartorna är inte Artdatacentrets material som sådant. Namn: Artdatacentret och ${a.wikidata}. Finlands kontur: Statistikcentralen 2026, ${a.cc}. ${a.method}, ${a.version}.`,
    groups: { all: "Alla", easy: "Stora och lätta", butterflies: "Dagfjärilar", owlets: "Nattflyn", geometers: "Mätare", others: "Övriga storfjärilar", tortricoidea: "Vecklare", pyraloidea: "Mott", gelechioidea: "Gelechioider", micros: "Övriga småfjärilar", twoyear: "Tvååriga" },
    micros: "Här finns de arter som har observerats i minst tio rutor. I norr är bara några få rutor väl undersökta för dessa grupper, så där är kartorna osäkra. Det finns ingen systematisk uppföljning av småfjärilar, så förändringarna har uppskattats med antagandet att de flesta arter inte har förändrats.",
    twoyear: "De här arterna observeras klart oftare vartannat år, åtminstone någonstans i Finland. De har valts ut ur observationerna med en statistisk modell. För de flesta beror det troligen på en tvåårig utveckling (eller parasiter), men alla arters livscykel är inte känd. På artens sida finns kartor för jämna och udda år.",
    elsewhere: (n) => `${n} träffar i andra grupper`,
    finbif: "Finlands Artdatacenter", method: "Metod och kod", version: "version",
  },
  en: {
    title: "Distribution maps of Finnish butterflies and moths",
    lead: "Where do butterflies and moths live now, and what has changed since the 1990s? The maps are estimated from observations with a statistical model that allows for some areas and years having been searched more than others. The darker the square, the more likely the species is to be found there by a good search. Green is new since the 1990s, pink is what has gone.",
    search: "Search by name or family", sort: "Order", byOrder: "Systematic", byName: "Alphabetical",
    byRange: "Most widespread first", byLikeness: "Similar maps side by side",
    count: (n) => `${n} species`, none: "No species found. Try a shorter search.", back: "All species",
    family: "Family", names: { fi: "In Finnish", sv: "In Swedish", en: "In English" }, also: "Also as",
    seen: "Observed", squares: (n) => (n === 1 ? "in 1 square" : `in ${n} squares`),
    all: "All years", even: "Even years", odd: "Odd years",
    legend: "probability that the species is found in a well-searched square",
    dots: "The marks are the most surprising observations of recent years: squares where the model did not expect the species.",
    marks: ["seen in at least three years since 2015", "in fewer years"],
    few: "There are few observations, so the map is uncertain: a single new square can change it a lot.",
    raw: "There are too few observations for the model. The marks are all the squares where the species has been observed.",
    byGrowth: "Most increased first", byDecline: "Most declined first",
    view: "On the map", views: { both: "Now and change", now: "Now only", change: "Change only" },
    old: "there already in the 1990s", gained: "new", lost: "gone", present: "now",
    time: "Time", play: "Show the change over time", between: (y, z) => `in ${z.toLocaleString("en")} squares, ${y.toLocaleString("en")} of them since 2021`,
    range: "Range", clear: (a, b) => `about ${a} squares in the 1990s, now about ${b}`, unclear: (b) => `about ${b} squares, no clear change in the whole country`,
    assumed: "No monitoring scheme covers this species, so the level of its change rests on the assumption that most such species have not changed.",
    mixed: "For butterflies and most larger moths, the level of change comes from monitoring schemes. The other species, mostly micros, have none, and their changes are estimated by assuming that most of them have not changed. The order between these two kinds of species is therefore only rough.",
    faint: "The more uncertain a change is, the paler it is drawn.", unsure: "change uncertain",
    still: "There are too few observations to show change.",
    split: (x) => `Change is not shown, as the species has been told apart from <i>${x}</i> only since the 2010s.`,
    with: (x) => `This includes the observations of <i>${x}</i>, as the two have been told apart only since the 2010s.`,
    laji: "The species at FinBIF", alike: "Similar maps",
    hint: "Point at a square to see its probability.", square: "Square", dot: "observed, though not expected",
    about: "The colour shows the probability of being recorded, not abundance. The squares are 10 × 10 km (Finnish uniform grid, YKJ).",
    credits: (y, d, a) => `Observations from ${y}: ${a.finbif}, downloaded ${d}, ${a.cc}. They have been gathered by square and the maps computed from them with a model, so the maps are not FinBIF data as such. Names: FinBIF and ${a.wikidata}. Outline of Finland: Statistics Finland 2026, ${a.cc}. ${a.method}, ${a.version}.`,
    groups: { all: "All", easy: "Large and easy", butterflies: "Butterflies", owlets: "Owlet moths", geometers: "Geometers", others: "Other macros", tortricoidea: "Tortricids", pyraloidea: "Pyralids", gelechioidea: "Gelechioids", micros: "Other micros", twoyear: "Two-year species" },
    micros: "These are the species observed in at least ten squares. In the north, only a few squares have been searched well for these groups, so the maps are uncertain there. No monitoring scheme covers the micros, so changes are estimated by assuming that most species have not changed.",
    twoyear: "These species are seen clearly more often every other year, at least somewhere in Finland. They were picked from the observations with a statistical model. For most, the cause is probably a two-year life cycle (or parasites), but not all of the life cycles are known. The page of a species has maps for even and odd years.",
    elsewhere: (n) => `${n} matching species in other groups`,
    finbif: "Finnish Biodiversity Information Facility", method: "Method and code", version: "version",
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

let meta, patterns, colours, outline, squareAt, lang, listed = [];
let year = "all", scrolled = 0, group, view = "both", time, playing;
const MICROS = ["tortricoidea", "pyraloidea", "gelechioidea", "micros"];
const EARLY = 3; // periods of the 1990s, which change is counted from

// Thumbnails are drawn when they first come near the screen.
const waiting = new WeakMap();
const nearby = new IntersectionObserver((entries) => {
  for (const { isIntersecting, target } of entries) {
    if (!isIntersecting) continue;
    nearby.unobserve(target);
    draw(target.firstChild, waiting.get(target), true);
  }
}, { rootMargin: "800px" });

// The maps, from patterns: see pack() in web.py

function unpack(bytes) {
  const out = {};
  let at = 0;
  for (const [name, { rows, columns, factors }] of Object.entries(meta.patterns.parts)) {
    out[name] = Array.from({ length: rows }, (_, i) => {
      const row = Float32Array.from(new Int8Array(bytes, at + i * columns, columns), (x) => x * factors[i]);
      return row;
    });
    at += rows * columns;
  }
  return out;
}

function sum(rows, weights, k, start) {
  // start plus the rows, each times its weight for map k
  const out = Float32Array.from(start);
  weights.forEach((w, i) => {
    const x = w[k], row = rows[i];
    for (let s = 0; s < out.length; s++) out[s] += x * row[s];
  });
  return out;
}

const PERIODS = () => patterns.own.length;
const LAST = () => PERIODS() - 2; // a map is a mean of two periods, time the number of the first

function logits(k, standing, period) {
  const J = patterns.changes.length, own = patterns.own[period][k];
  const rows = Array.from({ length: J }, (_, j) => patterns.moving[j * PERIODS() + period]);
  return sum(rows, patterns.changes, k, standing.map((x) => x + own));
}

function mean(k, standing, from, count) {
  // of logits and of probabilities
  const n = standing.length, x = new Float32Array(n), p = new Float32Array(n);
  for (let t = from; t < from + count; t++) {
    const y = logits(k, standing, t);
    for (let s = 0; s < n; s++) {
      x[s] += y[s] / count;
      p[s] += 1 / (1 + Math.exp(-y[s])) / count;
    }
  }
  return { x, p };
}

const standingOf = (k) => sum(patterns.standing, patterns.loadings, k, new Float32Array(meta.squares.length).fill(meta.patterns.level[k]));

function field(map, at = LAST()) {
  // p at the time and in the 1990s, and how sure the change is by square: 0 to 1, as fade() in web.py
  const standing = standingOf(map.map), now = mean(map.map, standing, at, 2);
  if (map.doubt === undefined) return { p: now.p };
  const n = now.p.length, then = mean(map.map, standing, 0, EARLY), sure = new Float32Array(n);
  const doubt = sum(patterns.doubt, patterns.doubts, map.doubt, new Float32Array(n).fill(meta.patterns.base[map.doubt]));
  for (let s = 0; s < n; s++) {
    const t = Math.min(Math.max((Math.abs(now.x[s] - then.x[s]) / Math.exp(doubt[s]) - 1) / 2, 0), 1);
    sure[s] = t * t * (3 - 2 * t);
  }
  return { p: now.p, old: then.p, sure };
}

const shades = new Map();
function shadesOf(map) {
  // of the present map, kept: comparing maps needs those of the whole group
  if (!shades.has(map.map)) shades.set(map.map, mean(map.map, standingOf(map.map), LAST(), 2).p.map((p) => p ** meta.gamma));
  return shades.get(map.map);
}

// Drawing

const INK = [[250, 250, 250], [108, 116, 128], [30, 36, 45]];
const GREEN = [[250, 250, 250], [47, 158, 85], [8, 81, 42]];
const GONE = [240, 106, 168]; // a wash over the rest
const UP = [[243, 243, 243], [77, 176, 108], [8, 81, 42]], DOWN = [[243, 243, 243], [226, 106, 162], [143, 18, 85]];

function ramp(stops, power) {
  return Array.from({ length: 256 }, (_, v) => {
    const t = 2 * (v / 255) ** power, i = Math.min(Math.floor(t), 1);
    return stops[i].map((a, k) => a + (stops[i + 1][k] - a) * (t - i));
  });
}

function makeColours(gamma) {
  const wash = Array.from({ length: 256 }, (_, v) => GONE.map((c) => 1 - (v / 255) ** gamma * (1 - c / 255)));
  return { ink: ramp(INK, gamma), green: ramp(GREEN, gamma), wash, up: ramp(UP, 0.9), down: ramp(DOWN, 0.9) };
}

const byte = (p) => Math.round(255 * Math.min(Math.max(p, 0), 1));

function colour(f, s) {
  const p = f.p[s], change = f.old ? f.sure[s] * (p - f.old[s]) : 0;
  if (view === "change") return change >= 0 ? colours.up[byte(change)] : colours.down[byte(-change)];
  const dark = colours.ink[byte(p)];
  if (view === "now" || !change) return dark;
  if (change < 0) return dark.map((x, i) => x * colours.wash[byte(-change)][i]);
  const share = change / Math.max(p, 1e-6), green = colours.green[byte(p)];
  return dark.map((x, i) => x + share * (green[i] - x));
}

function draw(canvas, map, smooth, at = LAST()) {
  const [e0, e1, n0, n1] = meta.extent, w = e1 - e0, h = n1 - n0;
  const c = canvas.getContext("2d"), scale = canvas.width / w;
  c.setTransform(1, 0, 0, 1, 0, 0);
  c.clearRect(0, 0, canvas.width, canvas.height);
  if (map.map !== null) {
    const f = field(map, at);
    const small = new OffscreenCanvas(w, h), s = small.getContext("2d"), image = s.createImageData(w, h);
    meta.squares.forEach(([e, n], i) => {
      image.data.set([...colour(f, i), 255], 4 * ((n1 - 1 - n) * w + e - e0));
    });
    s.putImageData(image, 0, 0);
    c.imageSmoothingEnabled = smooth;
    c.drawImage(small, 0, 0, canvas.width, canvas.height);
  }
  c.setTransform(scale, 0, 0, -scale, -e0 * scale, n1 * scale);
  c.lineWidth = (smooth ? 0.9 : 1.2) / scale;
  c.strokeStyle = smooth ? "#a5a9ae" : "#8d9299";
  c.stroke(outline);
  if (map.map !== null && (smooth || at !== LAST() || view === "change")) return; // small maps would drown in them
  // A filled dot for finds in many years, a ring for others.
  c.fillStyle = c.strokeStyle = "#e58a00";
  const r = meta.dot_size[map.map === null ? 1 : 0] / 2, line = r / 3;
  c.lineWidth = line;
  for (const [e, n, steady] of map.dots) {
    c.beginPath();
    c.arc(e + 0.5, n + 0.5, steady ? r : r - line / 2, 0, 7);
    if (steady) c.fill();
    else c.stroke();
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
  growth: (a, b) => (b.net ?? -9) - (a.net ?? -9),
  decline: (a, b) => (a.net ?? 9) - (b.net ?? 9),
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
  const t = TEXT[lang], mixed = ["growth", "decline"].includes(sort) && !MICROS.includes(group) && listed.some((s) => s.assumed);
  $("remark").textContent = [MICROS.includes(group) && t.micros, group === "twoyear" && t.twoyear, mixed && t.mixed].filter(Boolean).join(" ");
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
  if (s.map === null) return [];
  const mine = shadesOf(s), k = mine.length;
  const difference = (o) => {
    const other = shadesOf(o);
    let ab = 0, aa = 1e-9, bb = 1e-9;
    for (let i = 0; i < k; i++) {
      ab += mine[i] * other[i];
      aa += mine[i] ** 2;
      bb += other[i] ** 2;
    }
    return (aa + bb - 2 * ab) / Math.sqrt(aa * bb);
  };
  return meta.species
    .filter((o) => o !== s && o.map !== null && inGroup(o, g))
    .map((o) => [difference(o), o])
    .sort((a, b) => a[0] - b[0])
    .slice(0, 6)
    .map((x) => x[1]);
}

function drawLarge(s) {
  const canvas = $("map"), width = canvas.clientWidth * devicePixelRatio;
  canvas.width = Math.round(width);
  canvas.height = Math.round((width * 119) / 71);
  draw(canvas, shown(s), false, time);
  $("when").textContent = span(time);
  $("time").value = time;
}

const span = (t) => `${meta.first + t * meta.step}–${meta.first + (t + 2) * meta.step - 1}`;
const about = (n) => Number(n.toPrecision(2)).toLocaleString(lang);

function stop() {
  clearInterval(playing);
  playing = undefined;
  $("play").textContent = "▶";
}

function play() {
  if (playing) return stop();
  if (time === LAST()) time = 0;
  $("play").textContent = "❚❚";
  drawLarge(current());
  playing = setInterval(() => {
    time++;
    drawLarge(current());
    if (time >= LAST()) stop();
  }, 450);
}

function choices(id, all, texts, chosen, choose) {
  // a row of buttons, one of them pressed
  $(id).replaceChildren(...all.map((y) => {
    const b = document.createElement("button");
    b.textContent = texts[y];
    b.setAttribute("aria-pressed", y === chosen);
    b.onclick = () => { choose(y); $(id).querySelector("[aria-pressed=true]")?.focus(); };
    return b;
  }));
}

function setView(v) {
  view = v;
  try { localStorage.setItem("view", v); } catch {}
  $("view").value = v;
  for (const s of meta.species) { nearby.unobserve(s.tile); nearby.observe(s.tile); }
  if (current()) showSpecies(current());
}

function showLegend(map) {
  const t = TEXT[lang], bars = map.doubt === undefined
    ? (view === "change" ? [] : [["ink", t.present]])
    : { both: [["ink", t.old], ["green", t.gained], ["wash", t.lost]], now: [["ink", t.present]], change: [["up", t.gained], ["down", t.lost]] }[view];
  $("legend").hidden = map.map === null || !bars.length;
  $("legend").firstElementChild.replaceChildren(...bars.map(([name, text]) => {
    const d = document.createElement("div"), i = document.createElement("i");
    const c = Array.from({ length: 18 }, (_, k) => colours[name][k * 15].map((x) => Math.round(name === "wash" ? 250 * x : x)));
    i.style.background = `linear-gradient(to right, ${c.map((x) => `rgb(${x})`)})`;
    d.append(i, text);
    return d;
  }));
}

function showSpecies(s) {
  const t = TEXT[lang], map = shown(s);
  $("common").textContent = capital(common(s));
  $("common").style.fontStyle = s[lang] ? "" : "italic";
  $("latin").textContent = s[lang] ? s.name : "";
  const facts = [[t.family, [familyName(s), s.family].filter(Boolean).join(", ")]];
  for (const l of ["fi", "sv", "en"]) if (l !== lang && s[l]) facts.push([t.names[l], s[l]]);
  if (s.also.length) facts.push([t.also, `<i>${s.also.join(", ")}</i>`]);
  facts.push([t.seen, map.map === null || !map.recent ? t.squares(map.seen) : t.between(map.recent, map.seen)]);
  if (s.range) facts.push([t.range, s.clear ? t.clear(about(s.range[0]), about(s.range[1])) : t.unclear(about(s.range[1]))]);
  $("facts").innerHTML = facts.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("");
  choices("years", s.years ? ["all", ...Object.keys(s.years)] : [], t, year, (y) => { year = y; showSpecies(s); });
  const fitted = map.map !== null, moves = map.doubt !== undefined;
  choices("views", moves ? ["both", "now", "change"] : [], t.views, view, setView);
  $("times").hidden = !moves;
  showLegend(map);
  const key = `<span class="key"><i>●</i> ${t.marks[0]}, <i>○</i> ${t.marks[1]}.</span>`;
  $("note").innerHTML = !fitted
    ? `${t.raw} ${key}`
    : [s.with && t.with(s.with), map.seen <= meta.few && t.few, moves ? view !== "now" && [t.faint, s.assumed && t.assumed].filter(Boolean).join(" ") : s.split ? t.split(s.split) : t.still,
      map.dots.length && view !== "change" && `${t.dots} ${key}`].filter(Boolean).join(" ");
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
  if (map.map === null) return;
  if (i === undefined) { $("readout").textContent = t.hint; return; }
  const key = `${map.map}:${time}`, f = readSquare.key === key ? readSquare.field : field(map, time);
  Object.assign(readSquare, { key, field: f });
  const percent = (p) => (p < 0.01 ? "< 1 %" : `${Math.round(100 * p)} %`);
  const words = [`${t.square} ${n}:${e}: ${percent(f.p[i])}`];
  if (f.old) words.push(`1991–99 ${percent(f.old[i])}`);
  if (f.old && f.sure[i] < 0.5 && Math.abs(f.p[i] - f.old[i]) > 0.05) words.push(t.unsure);
  if (time === LAST() && map.dots.some((d) => d[0] === e && d[1] === n)) words.push(t.dot);
  $("readout").textContent = words.join(", ");
}

// Page

function show() {
  stop();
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
  for (const o of $("view").options) o.textContent = t.views[o.value];
  $("time").setAttribute("aria-label", t.time);
  $("play").setAttribute("aria-label", t.play);
  $("play").title = t.play;
  $("search").placeholder = t.search;
  $("search").setAttribute("aria-label", t.search);
  const date = (d) => new Date(d).toLocaleDateString({ fi: "fi-FI", sv: "sv-FI", en: "en-GB" }[l]);
  const { date: built, commit, clean } = meta.built;
  $("credits").innerHTML = t.credits(meta.years.join("–"), date(meta.downloaded), {
    version: `${t.version} ${date(built)} (${clean ? link(`${LINKS.method}/commit/${commit}`, commit) : `${commit}+`})`,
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
  const [m, f] = await Promise.all([load(`meta.json?v=${VERSION}`).then((r) => r.json()), load(`patterns.gz?v=${VERSION}`).then(unzip)]);
  if (m.version !== VERSION) {
    // The page is an old one from the browser's cache. Get the new one, but try only once for each version.
    if (sessionStorage.getItem("tried") === m.version) throw new Error("old version, please reload");
    sessionStorage.setItem("tried", m.version);
    await fetch(location.pathname, { cache: "reload" });
    location.reload();
    return;
  }
  meta = m;
  patterns = unpack(f);
  time = LAST();
  colours = makeColours(meta.gamma);
  outline = new Path2D();
  for (const ring of meta.border) ring.forEach(([e, n], i) => (i ? outline.lineTo(e, n) : outline.moveTo(e, n)));
  squareAt = new Map(meta.squares.map(([e, n], i) => [`${n}:${e}`, i]));
  try { if (localStorage.getItem("view") in TEXT.en.views) view = localStorage.getItem("view"); } catch {}
  $("view").value = view;
  $("time").max = LAST();
  lang = firstLanguage();
  for (const s of meta.species) {
    s.text = fold([s.name, s.fi, s.sv, s.en, ...s.also, s.family, ...Object.values(meta.families[s.family])].join(" "));
    s.tile = makeTile(s);
  }
  for (const b of document.querySelectorAll("[data-lang]")) b.onclick = () => setLanguage(b.dataset.lang);
  $("search").oninput = $("sort").onchange = showWall;
  group = (current()?.groups ?? meta.groups)[0] ?? "all";
  $("elsewhere").onclick = () => { group = "all"; showWall(); };
  $("view").onchange = () => setView($("view").value);
  $("time").oninput = () => { stop(); time = +$("time").value; drawLarge(current()); };
  $("play").onclick = play;
  $("map").onpointermove = $("map").onpointerdown = readSquare;
  addEventListener("hashchange", () => { year = "all"; time = LAST(); show(); if (current()) scrollTo(0, 0); });
  addEventListener("resize", () => current() && drawLarge(current()));
  addEventListener("keydown", (event) => {
    if (!current() || event.target.id === "time" || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === "Escape") location.hash = "";
    const a = $({ ArrowLeft: "prev", ArrowRight: "next" }[event.key]);
    if (a && !a.hidden) a.click();
  });
  setLanguage(lang);
}

start().catch((e) => {
  $("maps").textContent = `Karttoja ei voitu ladata. The maps could not be loaded. (${e.message})`;
});
