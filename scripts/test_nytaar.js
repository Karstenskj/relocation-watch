/* Adfærdstest af den fælles visning uden eksterne biblioteker. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const rod = path.resolve(__dirname, "..");
const kilde = fs.readFileSync(path.join(rod, "nytaar.js"), "utf8");
const nytaar = JSON.parse(fs.readFileSync(path.join(rod, "nytaar.json")));
const januar = JSON.parse(fs.readFileSync(path.join(rod, "januar.json")));
const robot = JSON.parse(fs.readFileSync(path.join(rod, "data.json")));
let antal = 0;
function tjek(navn, fn) { fn(); antal++; }
function start(lagerFejl = false) {
  const els = new Map(), events = {}, lager = new Map(), kald = [];
  const element = () => ({innerHTML: "", textContent: "", querySelectorAll: () => [], querySelector: () => null,
    addEventListener: (type, fn) => { events[type] = fn; }});
  const ny = element(); els.set("ny", ny);
  const c = {Intl, Date, Set, Map, Promise, console, window: {},
    document: {getElementById: id => { if (!els.has(id)) els.set(id, element()); return els.get(id); },
      createElement: element, head: {appendChild() {}}},
    localStorage: {getItem: k => { if (lagerFejl) throw Error("Lager lukket"); return lager.get(k) || null; },
      setItem: (k, v) => { if (lagerFejl) throw Error("Lager lukket"); lager.set(k, v); }},
    fetch: async (url, options) => { kald.push([url, options]); return {ok: true, json: async () => url.startsWith("data.json") ? robot : url.startsWith("januar.json") ? januar : nytaar}; }};
  vm.createContext(c);
  vm.runInContext(kilde.replace(/\}\)\(\);\s*$/, `globalThis.api = {sortering, minutter, koretid, S, liste, lookout, relocationKort, robotTekst,
    setData(d, r, j) { D=d; ROBOT=r; JAN=j; }, store};\n})();`), c);
  return {c, api: c.api, els, ny, events, lager, kald};
}
(async () => {
  const h = start(), {api} = h;
  const ids = xs => xs.map(x => x.id).join(",");
  tjek("Alle talbaserede sorteringer lægger ukendte bagest, også ved nul", () => {
    const make = (id, n) => ({id, pris_pp:n, besparelse_pct:n, besparelse_pp:n, ro:n, oplevelse_score:n, vurdering:n,
      bil:{km_i_alt:n}, rute:[{sted:"København"}, {koretid_fra_forrige:n == null ? null : `${n} min`}]});
    const xs = [make("ukendt", null), make("nul", 0), make("stor", 9), make("lille", 2), make("mangler")];
    for (const sort of ["pris", "km", "koretid"]) assert.equal(ids([...xs].sort(api.sortering[sort])), "nul,lille,stor,ukendt,mangler", sort);
    for (const sort of ["besparelse", "ro", "oplevelse", "vurdering"]) assert.equal(ids([...xs].sort(api.sortering[sort])), "stor,lille,nul,ukendt,mangler", sort);
    assert.equal(ids([...xs].sort(api.sortering.anbefalet)), ids(xs));
    assert.equal(ids([{id:"ukendt"}, {id:"overslag", pris_est:100}].sort(api.sortering.pris)), "overslag,ukendt");
  });
  tjek("Køretider parses uden at gætte på intervaller eller senere rutestop", () => {
    for (const [tekst, n] of [["ca. 2 t 05",125], ["1 time 20 minutter",80], ["2 timer og 15 min",135], ["ca. 1,5 t",90], ["35 min (anslået)",35], [null,null], ["2 til 3 t",null]]) {
      assert.equal(api.minutter(tekst), n, tekst);
    }
    assert.equal(api.koretid({rute:[{sted:"Hamborg"}, {koretid_fra_forrige:"2 t"}]}), null);
    assert.equal(api.koretid({rute:[{sted:"København"}, {}, {koretid_fra_forrige:"2 t"}]}), null);
  });
  tjek("Aktiviteter kombineres med land, og antal følger filtrene", () => {
    api.setData(nytaar, robot, false);
    api.S.land = "SE"; api.S.aktiviteter = new Set(["sauna", "hav"]);
    api.liste();
    const fund = nytaar.fund.filter(f => String(f.land).split(/[\/,]/).includes("SE") && f.aktiviteter.some(id => ["sauna", "hav"].includes(id)));
    assert.match(h.els.get("ny-count").textContent, new RegExp(`Viser ${fund.length} af`));
    for (const f of fund) assert.ok(h.els.get("ny-list").innerHTML.includes(`id="ny-f-${f.id}"`));
    const antalHav = nytaar.fund.filter(f => String(f.land).split(/[\/,]/).includes("SE") && f.aktiviteter.includes("hav")).length;
    assert.ok(h.els.get("ny-aktiviteter").innerHTML.includes(`Hav og strand (${antalHav})`));
  });
  tjek("Klik gemmer aktiviteter, og nulstilling viser alle", () => {
    const klik = id => h.events.click({target:{closest: selector => selector === "[data-akt]" ? {dataset:{akt:id}} : null}});
    klik("kultur");
    assert.ok(JSON.parse(h.lager.get("nytaar-aktiviteter")).includes("kultur"));
    klik("alle"); assert.equal(api.S.aktiviteter.size, 0);
    assert.deepEqual(JSON.parse(h.lager.get("nytaar-aktiviteter")), []);
  });
  tjek("Lookout skiller perioderne, viser status og sorterer manuelle sider", () => {
    const r = structuredClone(robot);
    r.deals = ["passer", "ukendt", "naesten", "nej"].map((fit, i) => ({...r.deals[0], fit, route:`Rute ${i}`, periods:["nytaar"]}));
    r.deals.push({...r.deals[0], route:"Kun januar", periods:["januar"]});
    r.manualCheck = [{name:"Lav", impact:"lav"}, {name:"Høj", impact:"høj"}, {name:"Middel", impact:"middel"}];
    api.setData(nytaar, r, false); let html = api.lookout();
    for (const tekst of ["Passer (1)", "Mangler tjek (1)", "Næsten (1)", "1 opslag opfylder ikke", "Sidst tjekket", "Alderskrav", "Se opslaget"]) assert.ok(html.includes(tekst), tekst);
    assert.ok(!html.includes("Kun januar")); assert.ok(!html.includes("Rute 3"));
    assert.ok(html.indexOf('>Høj<') < html.indexOf('>Middel<') && html.indexOf('>Middel<') < html.indexOf('>Lav<'));
    api.setData(januar, r, true); html = api.lookout();
    assert.ok(html.includes("Kun januar")); assert.ok(!html.includes("Rute 0"));
    r.deals = []; html = api.lookout();
    assert.ok(html.includes("Ingen bekræftet passende")); assert.ok(html.includes("9. januar"));
    assert.ok(html.includes("offentliggørelsesdatoer"));
  });
  tjek("Ekstern tekst escapes og usikre links fjernes", () => {
    const html = api.relocationKort({route:'<img src=x onerror="alert(1)">', url:"javascript:alert(1)", fitReason:"<script>"});
    assert.ok(!html.includes("<img")); assert.ok(!html.includes("<script>")); assert.ok(!html.includes("javascript:"));
    assert.ok(html.includes("&lt;img"));
    assert.equal(api.robotTekst("Set 2026-11-29T04:00:00Z. Kl. 12:30"), "Set 29. nov. kl. 05.00. Kl. 12.30");
  });
  await h.c.window.nytaarStart("nytaar.json");
  tjek("Fælles render har otte sorteringer og lookout øverst", () => {
    assert.equal((h.ny.innerHTML.match(/<option value="(?:anbefalet|pris|besparelse|ro|oplevelse|koretid|km|vurdering)"/g) || []).length, 8);
    assert.ok(h.ny.innerHTML.indexOf('<h2 id="ny-s-lookout"') < h.ny.innerHTML.indexOf('<h2 id="ny-s-bedste"'));
  });
  await h.c.window.nytaarStart("nytaar.json");
  tjek("Gentagen åbning genhenter robotdata med cachebeskyttelse", () => {
    assert.equal(h.kald.filter(([url]) => url.startsWith("data.json?t=")).length, 2);
    assert.ok(h.kald.every(([, options]) => options.cache === "no-store"));
  });
  h.lager.set("januar-aktiviteter", JSON.stringify(["ski", "fest"]));
  await h.c.window.nytaarStart("januar.json");
  tjek("Januar har egen lagring og intet festfilter", () => {
    assert.ok(api.S.aktiviteter.has("ski")); assert.ok(!api.S.aktiviteter.has("fest"));
    assert.ok(!h.els.get("ny-aktiviteter").innerHTML.includes('data-akt="fest"'));
  });
  const fejl = start(true); await fejl.c.window.nytaarStart("januar.json");
  tjek("Blokeret browserlager forhindrer ikke visningen", () => assert.ok(fejl.ny.innerHTML.includes("Relocation lookout")));
  fejl.c.fetch = async url => { if (url.startsWith("data.json")) throw Error("Offline"); return {ok:true,json:async()=>januar}; };
  await fejl.c.window.nytaarStart("januar.json");
  tjek("Robotfejl skjuler ikke feriefundene eller viser gamle robotdata", () => {
    assert.ok(fejl.ny.innerHTML.includes("Robotdata kunne ikke hentes"));
    assert.ok(fejl.els.get("ny-list").innerHTML.includes("ny-f-"));
    assert.ok(!fejl.ny.innerHTML.includes("Sidst tjekket"));
  });
  const race = start(), vent = [];
  race.c.fetch = url => new Promise(resolve => vent.push({url, resolve}));
  const gammel = race.c.window.nytaarStart("nytaar.json"), ny = race.c.window.nytaarStart("januar.json");
  for (const i of [2,3]) vent[i].resolve({ok:true,json:async()=>i===2?januar:robot});
  await ny;
  for (const i of [0,1]) vent[i].resolve({ok:true,json:async()=>i===0?nytaar:robot});
  await gammel;
  tjek("Hurtigt faneskift kan ikke overskrives af et ældre svar", () => {
    assert.ok(race.ny.innerHTML.includes('23. til 31. januar</span>'));
    assert.ok(!race.ny.innerHTML.includes('Nytår, alle fund</span>'));
  });
  console.log(`${antal} JavaScript-adfærdstest bestået`);
})().catch(err => { console.error(err); process.exitCode = 1; });
