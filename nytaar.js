/* Visningen "Nytår, alle fund". Henter nytaar.json og tegner i #ny. Bygges af scripts/build_nytaar.py. */
(() => {
const NY = document.getElementById("ny");
if (!NY) return;
const css = document.createElement("style");
css.textContent = `
body.vis-ny #stamp{display:none}
#ny{overflow-wrap:break-word}
#ny .list>*,#ny .ny-best>*,#ny .ny-head>div{min-width:0}
.ny-banner{background:var(--goodbg);border:1px solid var(--goodline);border-radius:12px;padding:11px 14px;font-size:.9rem;margin:0 0 14px}
.stats.s4{grid-template-columns:repeat(4,1fr)}
.stat .n.sm{font-size:1.2rem;line-height:1.35}
.ny-best{display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(250px,1fr))}
.ny-best .item{display:flex;flex-direction:column;gap:4px;padding:14px 15px}
.ny-rank{font-size:.68rem;font-weight:750;text-transform:uppercase;letter-spacing:.06em;color:var(--good)}
.ny-big{font-size:1.45rem;font-weight:760;letter-spacing:-.03em;line-height:1.15}
.ny-bar{display:flex;flex-wrap:wrap;gap:8px 10px;align-items:center;background:var(--card);border:1px solid var(--line);
  border-radius:12px;padding:10px 12px;margin:0 0 12px;box-shadow:var(--sh1)}
.ny-bar .lbl{width:100%;margin:0}
.ny-bar select{font:inherit;font-size:.86rem;padding:8px 10px;border-radius:9px;border:1px solid var(--line2);background:var(--bg);color:var(--ink);max-width:100%}
.ny-bar label{display:flex;align-items:center;gap:6px;font-size:.86rem;color:var(--ink2);min-height:36px}
.ny-bar input{width:18px;height:18px;margin:0}
.ny-akt{display:flex;flex-wrap:wrap;gap:7px;margin:0 0 12px}
.ny-akt button{font:inherit;font-size:.86rem;min-height:38px;cursor:pointer;color:var(--ink);border:1px solid var(--line2)}
.ny-akt button[aria-pressed="true"]{background:var(--accent);color:var(--card);border-color:var(--accent)}
.ny-count{font-size:.82rem;color:var(--muted);margin:0 0 10px}
.deal.ny-tilbud{border-color:var(--goodline)}
.ny-tjek{background:var(--warnbg);border:1px solid var(--warnline);border-radius:11px;padding:10px 13px;margin:12px 0 0;font-size:.88rem}
.ny-tjek .lbl{color:var(--warn)}
#ny .deal{scroll-margin-top:72px}
.ny-head{display:flex;gap:12px;align-items:flex-start;justify-content:space-between}
.ny-star{flex:none;width:42px;height:42px;border-radius:11px;border:1px solid var(--line2);background:var(--card);
  color:var(--muted);font-size:1.3rem;line-height:1;cursor:pointer}
.ny-star[aria-pressed="true"]{color:#c98a00;background:var(--warnbg);border-color:var(--warnline)}
.lbl{font-size:.68rem;color:var(--muted);text-transform:uppercase;letter-spacing:.06em;margin-right:6px}
details.sub{border-top:1px solid var(--line);margin-top:10px;padding-top:8px}
.item>details.sub:first-child{border-top:0;margin-top:0;padding-top:0}
details.sub>summary{cursor:pointer;font-weight:650;font-size:.92rem;list-style:none;display:flex;justify-content:space-between;gap:10px;min-height:28px;align-items:center}
details.sub>summary::-webkit-details-marker{display:none}
details.sub>summary::after{content:"▸";color:var(--muted);transition:transform .15s}
details.sub[open]>summary::after{transform:rotate(90deg)}
.ny-row{padding:10px 0;border-bottom:1px dashed var(--line)}
.ny-row:last-child{border-bottom:0}
.ny-row .t{font-weight:640;font-size:.93rem;letter-spacing:-.01em}
.ny-row .d{font-size:.86rem;color:var(--ink2);margin-top:3px}
.ny-links{display:flex;gap:8px 14px;flex-wrap:wrap;align-items:center;margin-top:8px;font-size:.86rem}
.btn.sm{margin-top:0;padding:8px 13px;font-size:.84rem}
.ny-pc{display:grid;grid-template-columns:1fr 1fr;gap:4px 14px;margin:0;padding-left:18px;font-size:.87rem;color:var(--ink2)}
.ny-todo{display:flex;gap:11px;align-items:flex-start;cursor:pointer}
.ny-todo input{flex:none;width:20px;height:20px;margin:2px 0 0}
.ny-todo.done .t{text-decoration:line-through;color:var(--muted)}
.tag.good{background:var(--goodbg);color:var(--good)} .tag.warn{background:var(--warnbg);color:var(--warn)}
h3.ny-h3{font-size:.98rem;letter-spacing:-.02em;margin:22px 0 8px}
.ny-ledig{display:inline-flex;align-items:center;gap:5px;font-size:.74rem;font-weight:720;padding:4px 10px;border-radius:8px;background:var(--good);color:var(--card);line-height:1.35}
.tag.ny-nyt{background:var(--accent);color:var(--card);font-weight:750;letter-spacing:.04em}
button.tag,button.btn{border:0;cursor:pointer;font-family:inherit}
.ny-nytbar{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;justify-content:space-between;margin:0 0 14px;padding:10px 14px;font-size:.9rem;
  border-radius:12px;background:color-mix(in srgb,var(--accent) 9%,var(--card));border:1px solid color-mix(in srgb,var(--accent) 35%,var(--line))}
.ny-hop{display:flex;flex-wrap:wrap;gap:7px;margin:0 0 18px}
.ny-hop button{font:inherit;font-size:.8rem;font-weight:640;min-height:36px;padding:6px 11px;border-radius:8px;cursor:pointer;
  background:var(--card);border:1px solid var(--line);color:var(--accent);box-shadow:var(--sh1)}
#ny h2{scroll-margin-top:70px}
.ny-head .btn{flex:none}
.ny-msg{white-space:pre-line;font-size:.88rem;color:var(--ink2);background:var(--bg2);border-radius:10px;padding:10px 12px;margin-top:6px;-webkit-user-select:text;user-select:text}
.ny-sum{display:flex;justify-content:space-between;align-items:baseline;gap:12px;padding:7px 0;border-bottom:1px dashed var(--line);font-size:.88rem;color:var(--ink2)}
.ny-sum b{white-space:nowrap;color:var(--ink)}
.ny-sum.i-alt{border-bottom:0;font-weight:700;color:var(--ink)}
.ny-kilde{display:block;font-size:.76rem;color:var(--muted)}
.ny-ul{margin:0;padding:6px 0 4px 18px;font-size:.87rem;color:var(--ink2)}
.ny-pak{display:grid;gap:8px;padding:4px 0 6px}
.grid.ny-g4{grid-template-columns:repeat(4,1fr)}
@media(max-width:560px){.stats.s4,.grid.ny-g4{grid-template-columns:1fr 1fr}.ny-pc{grid-template-columns:1fr}.ny-bar select{flex:1 1 140px}}
`;
document.head.appendChild(css);

const e = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const ok = u => typeof u === "string" && /^https?:\/\/[^\s"'<>]+$/i.test(u.trim()) ? u.trim() : null;
const a = (u, html, cls, goto) => {
  const intern = u === "#nytaar" || u === "#januar" || u === "#flyttebiler";
  const href = intern ? u : ok(u);
  return href ? `<a${cls ? ` class="${e(cls)}"` : ""} href="${e(href)}"${intern ? "" : ' target="_blank" rel="noopener"'}${goto ? ` data-goto="${e(goto)}"` : ""}>${html}</a>` : "";
};
const kr = n => n == null ? "ukendt" : e(`${Math.round(n).toLocaleString("da-DK")} kr.`);
/* Alle tider vises i dansk tid, uanset hvor siden læses fra, fx "29. nov. kl. 12.10". En ren dato har ingen tidszone. */
const MDR = ["jan.", "feb.", "mar.", "apr.", "maj", "jun.", "jul.", "aug.", "sep.", "okt.", "nov.", "dec."];
const KBH = (() => { try { return new Intl.DateTimeFormat("en-GB", {timeZone: "Europe/Copenhagen", month: "numeric", day: "numeric", hour: "2-digit", minute: "2-digit", hourCycle: "h23"}); } catch (_) { return null; } })();
const dele = iso => {
  const s = String(iso || ""), d = s.match(/^(\d{4})-(\d{2})-(\d{2})$/), t = new Date(s);
  if (d) return {dag: +d[3], md: +d[2]};
  if (!s || isNaN(t) || !KBH) return null;
  const p = Object.fromEntries(KBH.formatToParts(t).map(x => [x.type, x.value]));
  return {dag: +p.day, md: +p.month, kl: `${p.hour}.${p.minute}`};
};
const dag = iso => { const p = dele(iso); return p ? `${p.dag}. ${MDR[p.md - 1]}` : ""; };
const kl = iso => { const p = dele(iso); return p && p.kl ? p.kl : ""; };
const tid = iso => { const p = dele(iso); return p ? dag(iso) + (p.kl ? ` kl. ${p.kl}` : "") : ""; };
const maps = q => "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(q);
const navn = s => String(s || "").split(",")[0].replace(/\(.*?\)/g, "").trim();
const sted = (x, by) => x.adresse ? `${x.adresse}, ${by || ""}` : `${navn(x.navn)}, ${by || ""}`;
const kort = (x, by) => (x.adresse || x.navn) ? a(maps(sted(x, by)), "Kort") : "";
const LAND = {DK: "Danmark", SE: "Sverige", NO: "Norge", DE: "Tyskland", PL: "Polen", CZ: "Tjekkiet", EE: "Estland", LV: "Letland",
  LT: "Litauen", FI: "Finland", NL: "Holland", AT: "Østrig"};
const lande = f => String(f.land || "").split(/[\/,]/).map(x => x.trim()).filter(Boolean);
const landNavn = f => lande(f).map(x => LAND[x] || x).join(" og ") || "Land ukendt";
const TYPE = {roadtrip: "Roadtrip", hytte: "Hytte", by: "By", natur: "Natur", krydstogt: "Krydstogt", retreat: "Retreat", sommerhus: "Sommerhus", andet: "Andet"};
const roadtrip = f => f.type === "roadtrip" || f.type === "hytte";
const KAT = ["Egen bil", "Flyttebil", "Tog", "Bus", "Færge", "Fly", "Andet"];
const store = {
  raw(k) { try { const v = JSON.parse(localStorage.getItem(k)); return Array.isArray(v) ? v : null; } catch (_) { return null; } },
  get(k) { return new Set(store.raw(k) || []); },
  set(k, s) { try { localStorage.setItem(k, JSON.stringify([...s])); } catch (_) {} }
};
const stars = store.get("nytaar-gemt"), done = store.get("nytaar-todo"), pakket = store.get("nytaar-pakket");
let sete = store.raw("nytaar-sete");
let JAN = false, FIL = "nytaar.json";
const HX = () => JAN ? "#januar" : "#nytaar";   // null ved første besøg, så intet står som nyt
const S = {land: "", type: "", roadtrips: false, tilbud: false, gemte: false, ledige: false, nye: false, sort: "anbefalet", alle: false, aktiviteter: new Set()};
let D = null, ROBOT = null, robotFejl = "", hentning = 0, nye = new Set(), BESK = [], PAK = [];
const arr = v => Array.isArray(v) ? v : [];
const AKT = {sauna: "Sauna og vinterbad", hav: "Hav og strand", natur: "Vandring og natur", "soe-skov": "Sø og skov", ski: "Ski og sne", "by-mad": "By og mad", kultur: "Kultur og museer", fest: "Fest og nytårsliv", "arbejde-ro": "Kun arbejde og ro"};
const aktivitetTags = f => arr(f.aktiviteter).filter(id => AKT[id] && (!JAN || id !== "fest")).map(id => `<span class="tag">${e(AKT[id])}</span>`).join("");
const aktivitetKey = () => JAN ? "januar-aktiviteter" : "nytaar-aktiviteter";
const tal = v => typeof v === "number" && Number.isFinite(v) ? v : null;
const cmp = (x, y, ned = false) => x == null ? (y == null ? 0 : 1) : y == null ? -1 : ned ? y - x : x - y;
const pris = f => tal(f.pris_pp) ?? tal(f.pris_est);
const minutter = tekst => {
  const s = String(tekst || "").toLowerCase().replace(/,/g, ".");
  // Et interval har ingen entydig værdi, så det bliver ved de ukendte.
  if (/\d\s*[-–]|\d\s+til\s+\d/.test(s)) return null;
  const timer = s.match(/\b(\d+(?:\.\d+)?)\s*(?:t(?:ime(?:r)?)?|h)\b(?:\s*(\d{1,2})(?!\d))?/);
  const min = s.match(/\b(\d+)\s*min(?:utter)?\b/);
  return timer ? +timer[1] * 60 + (min ? +min[1] : +(timer[2] || 0)) : min ? +min[1] : null;
};
const koretid = f => {
  const r = arr(f.rute);
  if (r.length < 2 || !/københavn|copenhagen|\bcph\b/i.test(r[0].sted || "")) return null;
  return minutter(r[1].koretid_fra_forrige);
};
const sortering = {
  anbefalet: () => 0,
  pris: (x, y) => cmp(pris(x), pris(y)),
  besparelse: (x, y) => cmp(tal(x.besparelse_pct), tal(y.besparelse_pct), true) || cmp(tal(x.besparelse_pp), tal(y.besparelse_pp), true),
  ro: (x, y) => cmp(tal(x.ro), tal(y.ro), true),
  oplevelse: (x, y) => cmp(tal(x.oplevelse_score), tal(y.oplevelse_score), true),
  koretid: (x, y) => cmp(koretid(x), koretid(y)),
  km: (x, y) => cmp(tal(x.bil?.km_i_alt), tal(y.bil?.km_i_alt)),
  vurdering: (x, y) => cmp(tal(x.vurdering), tal(y.vurdering), true)
};
const host = u => u.replace(/^https?:\/\/(www\.)?/i, "").split(/[/?#]/)[0];
const belob = v => typeof v === "number" ? kr(v) : v ? e(v) : "ukendt";
const cap = s => { s = String(s ?? ""); return s.charAt(0).toUpperCase() + s.slice(1); };
const paen = k => k === "dkk" ? "I kroner" : cap(String(k).replace(/_/g, " ").replace(/\bdkk\b/gi, "kr.").replace(/aa/g, "å").replace(/ae/g, "æ").replace(/oe/g, "ø"));
const naar = v => typeof v === "string" && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(v) && !isNaN(new Date(v)) ? tid(v) : /^\d{4}-\d{2}-\d{2}$/.test(String(v)) ? dag(v) : v;
/* Tekst med links. Adresser bliver til links via a(), alt andet escapes. */
const txt = s => String(s ?? "").split(/(https?:\/\/[^\s"'<>]+)/i).map((p, i) => {
  if (!(i % 2)) return e(p);
  const m = p.match(/^(.*?)([.,;:!?)\]]*)$/);
  return (a(m[1], e(host(m[1]))) || e(m[1])) + e(m[2]);
}).join("");
const vis = v => v == null ? "" : Array.isArray(v) ? v.map(vis).filter(Boolean).join("<br>")
  : typeof v === "object" ? Object.entries(v).filter(([, x]) => x != null && x !== "").map(([k, x]) => /^(kilde|url)$/i.test(k)
    ? (ok(x) ? a(x, "Kilde") : `${lbl("Kilde")}${vis(x)}`) : /^tekst$/i.test(k) ? vis(x) : `${lbl(paen(k))}${vis(x)}`).join(" ")
  : typeof v === "string" && naar(v) !== v ? e(naar(v)) : txt(v);
/* Kun udbyderens egen kalender giver "Ledig ifølge kalender". Set hos tredjepart tæller ikke som bekræftet. */
const ledigTag = f => {
  if (!f || !(f.ledig || f.ledig_tredjepart)) return "";
  const navn = !f.ledig ? "Set ledig hos tredjepart" : f.kortophold ? "Ledig ifølge kalender, kortophold skal aftales" : "Ledig ifølge kalender";
  const t = e(`${navn}, tjekket ${tid(f.ledig_tjekket_iso) || f.ledig_tjekket || "uden tidspunkt"}`);
  return f.ledig ? `<span class="ny-ledig">✓ ${t}</span>` : `<span class="tag warn">${t}</span>`;
};
const harLedig = f => f && (f.ledig || f.ledig_tredjepart);
const nyTag = f => f && nye.has(f.id) ? `<span class="tag ny-nyt">Ny</span>` : "";
const tjekLbl = f => f.ledig ? "Bekræft pris og ledighed hos udbyderen" : "Tjek selv, om der er plads";
const planTag = f => arr(D.planer).some(p => p && p.id === f.id) ? `<button type="button" class="tag good" data-hop="ny-p-${e(f.id)}">Se planen</button>` : "";

const lbl = t => `<span class="lbl">${e(t)}</span>`;
const tekst = (k, titel) => k && k.tekst ? `<div class="ny-row"><div class="t">${e(titel)}</div><div class="d">${e(k.tekst)}</div>
  ${k.kilde ? `<div class="ny-links">${a(k.kilde, "Kilde")}${arr(k.kilder).map(u => a(u, "Flere kilder")).join("")}</div>` : k.kilde_tekst ? `<div class="d">Kilde ${e(k.kilde_tekst)}</div>` : ""}</div>` : "";
const sub = (titel, n, html) => html ? `<details class="sub"><summary><span>${e(titel)}${n ? ` (${e(n)})` : ""}</span></summary>${html}</details>` : "";
const ledig = o => o.ledig_status === "bekraeftet" ? "good" : /^udsolgt/i.test(o.ledighed || "") ? "warn" : "";

function bilRows(b) {
  if (!b) return "";
  return `<div class="ny-row"><div class="t">Biloverslag for to</div>
    <div class="d">${lbl("Afstand")}${b.km_i_alt != null ? `${e(b.km_i_alt)} km` : "ukendt"}</div>
    ${[["Brændstof", b.braendstof_dkk], ["Broer og færger", b.broer_faerger_dkk], ["Parkering", b.parkering_dkk],
      ...("norske_bompenge_dkk" in b ? [["Norske bompenge", b.norske_bompenge_dkk]] : [])]
      .map(([t, v]) => `<div class="d">${lbl(t)}${v == null ? "ikke set" : kr(v)}</div>`).join("")}
    ${b.broer_faerger_budget_dkk != null ? `<div class="d">Budget til broer og færger ${kr(b.broer_faerger_budget_dkk)}. Datopris ikke set.</div>` : ""}
    <div class="d">${lbl("I alt")}${b.i_alt_dkk == null ? "ukendt, der mangler udgifter" : `${kr(b.i_alt_dkk)} for to, ${kr(b.pr_person_dkk)} pr. person`}</div>
    ${b.note ? `<div class="d">${e(b.note)}</div>` : ""}</div>`;
}

function prisCells(f) {
  return `<div class="grid ny-g4">
   <div class="cell ${f.under_maal ? "ok" : ""}"><div class="k">Pris pr. person</div><div class="v">${f.pris_pp != null ? kr(f.pris_pp) : f.pris_est != null ? `ca. ${kr(f.pris_est)}` : "Ukendt"}</div>${f.pris_pp == null && f.pris_est != null ? `<div class="k">overslag, ikke en datopris</div>` : ""}</div>
   <div class="cell"><div class="k">Normalpris</div><div class="v">${f.normal_pp != null ? kr(f.normal_pp) : "Ukendt"}</div></div>
   <div class="cell ${f.besparelse_pp ? "ok" : ""}"><div class="k">Besparelse</div><div class="v">${f.besparelse_pp ? `${kr(f.besparelse_pp)}, ${e(f.besparelse_pct)} %` : "Ingen kendt"}</div></div>
   <div class="cell"><div class="k">Vurdering</div><div class="v">${f.vurdering != null ? `${e(f.vurdering)} af 10` : "Ukendt"}</div></div></div>`;
}

function card(f) {
  const st = stars.has(f.id);
  const where = f.lat != null ? maps(`${f.lat},${f.lon}`) : f.by ? maps(`${f.by}, ${landNavn(f)}`) : null;
  const badge = f.tilbud ? `<span class="tag good">${e(f.besparelse_pct)} % under normalpris</span>`
    : f.besparelse_pct ? `<span class="tag">${e(f.besparelse_pct)} % under normalpris</span>` : "";
  const reserve = !f.ro || !f.ro_tekst ? `<span class="tag">Reserve, arbejdsro ikke vurderet</span>` : "";
  const rute = (f.rute || []).map(s => `<div class="ny-row"><div class="t">${e(s.sted)}</div>
    <div class="d">${lbl("Nætter eller besøg")}${e(s.naetter || "ikke oplyst")}</div>
    <div class="d">${lbl("Køretid fra forrige stop")}${e(s.koretid_fra_forrige || "ikke oplyst")}${s.km != null ? `, ${e(s.km)} km` : ""}</div>
    ${s.hvorfor ? `<div class="d">${e(s.hvorfor)}</div>` : ""}</div>`).join("");
  const L = f.lockin || {};
  const lock = (L.tekst ? `<div class="ny-row"><div class="d">${e(L.tekst)}</div></div>` : "") + (L.steder || []).map(s => `<div class="ny-row">
     <div class="t">${a(s.url, e(s.navn)) || e(s.navn)}</div>
     <div class="d">${lbl("Åbent 29. til 31. dec.")}${e(s.aabent || "ukendt")}</div>
     <div class="d">${lbl("Pris")}${e(s.pris || "ukendt")}</div>
     <div class="ny-links">${kort(s, s.by)}</div></div>`).join("");
  const opl = (f.oplevelser || []).map(o => `<div class="ny-row">
     <div class="t">${a(o.url, e(o.navn)) || e(o.navn)}</div>${o.tekst ? `<div class="d">${e(o.tekst)}</div>` : ""}
     <div class="d">${lbl("Pris")}${e(o.pris || "ukendt")}</div><div class="d">${lbl("Åbent")}${e(o.aabent || "ukendt")}</div>
     <div class="ny-links">${kort(o, o.by)}</div></div>`).join("");
  const ov = (f.overnatning || []).map(o => `<div class="ny-row">
     <div class="t">${a(o.url, e(o.navn)) || e(o.navn)}</div>
     ${o.vaerelse ? `<div class="d">${e(o.vaerelse)}</div>` : ""}
     <div class="d">${lbl("Nætter")}${e(o.naetter || "ukendt")}</div>
     <div class="d">${lbl("Pris")}${o.pris_dkk_for_to != null ? `${kr(o.pris_dkk_for_to)} for to, ${kr(o.pris_dkk_pp)} pr. person` : "ukendt"}${o.pris_total != null && o.valuta && !(o.valuta === "DKK" && o.pris_total === o.pris_dkk_for_to) ? ` (${e(o.pris_total.toLocaleString("da-DK"))} ${e(o.valuta)})` : ""}</div>
     <div class="tags"><span class="tag ${ledig(o)}">${e(o.ledighed)}</span>${o.ledig_status === "tredjepart" ? `<span class="tag warn">Set ledig hos tredjepart</span>` : ""}<span class="tag">Tjekket ${e(tid(o.tjekket_iso) || o.tjekket || "ukendt")}</span>${o.kilde && o.ledig_status !== "tredjepart" ? `<span class="tag">${e(o.kilde)}</span>` : ""}</div>
     ${o.telefon ? `<div class="d">${lbl("Telefon")}${e(o.telefon)}</div>` : ""}
     ${o.note ? `<div class="d">${e(o.note)}</div>` : ""}
     <div class="ny-links">${a(o.booking_url, "Book med datoer", "btn sm")}${kort(o, o.by)}</div></div>`).join("");
  const tr = (f.transport || []).map(transportRow).join("");
  const pc = (f.fordele || []).length || (f.ulemper || []).length ? `<div class="ny-row"><div class="t">Fordele</div><ul class="ny-pc">${(f.fordele || []).map(x => `<li>${e(x)}</li>`).join("") || "<li>Ingen skrevet</li>"}</ul></div>
     <div class="ny-row"><div class="t">Ulemper</div><ul class="ny-pc">${(f.ulemper || []).map(x => `<li>${e(x)}</li>`).join("") || "<li>Ingen skrevet</li>"}</ul></div>` : "";
  const src = (f.kilder || []).map(u => a(u, e(u.replace(/^https?:\/\/(www\.)?/i, "").split(/[/?#]/)[0]))).filter(Boolean).join(" · ");
  return `<article class="deal${f.tilbud ? " ny-tilbud" : ""}" id="ny-f-${e(f.id)}"><div class="body">
   <div class="ny-head"><div>
     <div class="prov">${e(f.titel)}</div>
     <div class="plat">${e([f.by, landNavn(f)].filter(Boolean).join(", "))} · ${e(TYPE[f.type] || f.type)} · ${e(f.omraade)}</div>
     <div class="tags">${nyTag(f)}${ledigTag(f)}${badge}${reserve}${aktivitetTags(f) || `<span class="tag">Aktiviteter ikke beskrevet</span>`}${f.under_maal ? `<span class="tag good">Under ${kr(D.maal_pp)} pr. person</span>` : ""}${f.frist ? `<span class="tag warn">Frist ${e(dag(f.frist))}</span>` : ""}${planTag(f)}</div>
   </div><button class="ny-star" type="button" data-star="${e(f.id)}" aria-pressed="${st}" aria-label="Gem til senere" title="Gem til senere">${st ? "★" : "☆"}</button></div>
   ${f.tjek_selv ? `<div class="ny-tjek">${lbl(tjekLbl(f))}${(f.tjek_noter || []).map(x => `<div>${e(x)}</div>`).join("")}</div>` : ""}
   ${prisCells(f)}
   ${f.ro != null || f.ro_tekst ? `<div class="ny-row"><div class="t">Ro til arbejde${f.ro != null ? ` ${e(f.ro)} af 10` : " ikke vurderet"}</div><div class="d">${e(f.ro_tekst || "Bevis ikke oplyst.")}</div></div>` : ""}
   ${f.oplevelse_score != null ? `<p class="meta">${lbl("Oplevelse")}${e(f.oplevelse_score)} af 10</p>` : ""}
   ${f.pitch ? `<p class="why">${e(f.pitch)}</p>` : ""}
   ${f.hvorfor_billigt ? `<p class="meta">${lbl("Hvorfor billigt")}${e(f.hvorfor_billigt)}</p>` : ""}
   ${f.frist_tekst && !(f.hvorfor_billigt || "").includes(f.frist_tekst) ? `<p class="meta">${lbl("Frist")}${e(f.frist_tekst)}</p>` : ""}
   <p class="meta">${lbl("Tjekket")}${e(tid(f.tjekket_iso) || f.tjekket_tekst || "ukendt")}${where ? ` · ${a(where, "Kort")}` : ""}</p>
   ${sub("Rute fra København", (f.rute || []).length, rute)}
   ${sub("Bilens udgifter", 0, bilRows(f.bil))}
   ${sub("Nytårsaften og nytårsdag", 0, tekst(f.nytaar, "Nytårsaften") + tekst(f.nytaarsdag, "Nytårsdag"))}
   ${sub("Arbejde 29. til 31. dec.", (L.steder || []).length, lock)}
   ${sub("Oplevelser", (f.oplevelser || []).length, opl)}
   ${sub("Overnatning", (f.overnatning || []).length, ov)}
   ${sub("Transport", (f.transport || []).length, tr)}
   ${sub("Regnestykke", 0, f.regnestykke ? `<div class="ny-row"><div class="d">${e(f.regnestykke)}</div></div>` : "")}
   ${sub("Fordele og ulemper", 0, pc)}
   ${sub("Kilder", (f.kilder || []).length, src ? `<div class="ny-row"><div class="d">${src}</div></div>` : "")}
  </div></article>`;
}

function transportRow(t) {
  return `<div class="ny-row">
   <div class="t">${e([t.maade, t.straekning].filter(Boolean).join(", ") || "Transport")}</div>
   ${t.fund ? `<div class="d">${lbl("Til")}${a(HX(), e(t.fund), "", t.fund_id)}</div>` : ""}
   <div class="d">${lbl("Pris")}${t.pris_for_to != null ? `${kr(t.pris_for_to)} for to tur retur, ${kr(t.pris_pp)} pr. person` : "ukendt"}</div>
   ${t.afgang ? `<div class="d">${lbl("Afgang")}${e(t.afgang)}</div>` : ""}
   <div class="d">${lbl("Tjekket")}${e(tid(t.tjekket_iso) || t.tjekket || "ukendt")}</div>
   ${t.note ? `<div class="d">${e(t.note)}</div>` : ""}
   ${ok(t.url) ? `<div class="ny-links">${a(t.url, "Åbn")}</div>` : ""}</div>`;
}

const grundfilter = f => (!S.land || lande(f).includes(S.land)) && (!S.type || f.type === S.type) && (!S.roadtrips || roadtrip(f)) && (!S.tilbud || f.tilbud) && (!S.gemte || stars.has(f.id))
  && (!S.ledige || f.ledig) && (!S.nye || nye.has(f.id));

function aktivitetChips() {
  const fs = D.fund.filter(grundfilter);
  const valg = Object.entries(AKT).filter(([id]) => (!JAN || id !== "fest") && (S.aktiviteter.has(id) || D.fund.some(f => arr(f.aktiviteter).includes(id))));
  document.getElementById("ny-aktiviteter").innerHTML = `<button type="button" class="chip" data-akt="alle" aria-pressed="${!S.aktiviteter.size}">Alle aktiviteter (${e(fs.length)})</button>`
    + valg.map(([id, navn]) => `<button type="button" class="chip" data-akt="${e(id)}" aria-pressed="${S.aktiviteter.has(id)}">${e(navn)} (${e(fs.filter(f => arr(f.aktiviteter).includes(id)).length)})</button>`).join("");
}

function liste() {
  // Flere aktiviteter betyder mindst én af de valgte. De øvrige filtre gælder samtidig.
  let fs = D.fund.filter(f => grundfilter(f) && (!S.aktiviteter.size || arr(f.aktiviteter).some(id => S.aktiviteter.has(id))));
  fs = [...fs].sort(sortering[S.sort] || sortering.anbefalet);
  aktivitetChips();
  const nl = D.fund.filter(f => f.ledig).length;
  document.getElementById("ny-count").textContent = `Viser ${fs.length} af ${D.fund.length} fund.${nl ? ` ${nl} er bekræftet ledige ${JAN ? "23. til 31. januar" : "i nytårsugen"}.` : ""}`;
  document.getElementById("ny-list").innerHTML = fs.length ? fs.map(card).join("")
    : `<div class="empty">Ingen fund passer til filtrene.${S.gemte && !stars.size ? " Du har ikke gemt nogen endnu. Tryk på stjernen på et fund." : ""}</div>`;
}

function todo() {
  const vis = new Set(S.alle ? D.fund.map(f => f.id) : [...D.bedste, ...stars]);
  const rank = id => { const i = D.fund.findIndex(f => f.id === id); return i < 0 ? 999 : i; };
  const ts = D.todo.filter(t => vis.has(t.fund_id)).sort((x, y) => (y.tjek_selv - x.tjek_selv) ||
    ((x.frist || "9999") < (y.frist || "9999") ? -1 : (x.frist || "9999") > (y.frist || "9999") ? 1 : 0) || (y.haster - x.haster) || rank(x.fund_id) - rank(y.fund_id));
  const n = ts.filter(t => done.has(t.id)).length;
  document.getElementById("ny-todo").innerHTML = ts.length ? `<p class="ny-count">${n} af ${ts.length} klaret.</p><div class="list">${ts.map(t => `<div class="item">
    <label class="ny-todo${done.has(t.id) ? " done" : ""}"><input type="checkbox" data-todo="${e(t.id)}"${done.has(t.id) ? " checked" : ""}>
    <span><span class="t">${e(t.tekst)}</span><span class="d" style="display:block">${e(t.fund)}${t.note ? `. ${e(t.note)}` : ""}</span></span></label>
    <div class="tags">${t.tjek_selv ? `<span class="tag warn">Tjek selv</span>` : ""}${t.frist ? `<span class="tag warn">Frist ${e(dag(t.frist))}</span>` : `<span class="tag">Frist ukendt</span>`}${t.haster && !t.tjek_selv && !/^Book senest/.test(t.tekst) ? `<span class="tag warn">Få pladser tilbage</span>` : ""}${ok(t.url) ? a(t.url, "Åbn", "tag") : ""}</div></div>`).join("")}</div>`
    : `<div class="empty">Intet at booke endnu.</div>`;
}

function budgetStatus(rows, total) {
  const budget = arr(rows).filter(b => b && typeof b === "object");
  const ukendte = budget.filter(b => typeof b.pr_person_dkk !== "number").map(b => b.post || "Post");
  return { ukendte, total: ukendte.length ? budget.reduce((sum, b) => sum + (typeof b.pr_person_dkk === "number" ? b.pr_person_dkk : 0), 0) : total };
}
function budgetRows(rows, total) {
  const status = budgetStatus(rows, total);
  return arr(rows).filter(b => b && typeof b === "object").map(b => `<div class="ny-sum"><span>${e(b.post || "Post")}${b.kilde ? `<span class="ny-kilde">${ok(b.kilde) ? a(b.kilde, "Kilde") : vis(b.kilde)}</span>` : ""}</span><b>${belob(b.pr_person_dkk)}</b></div>`).join("")
    + (status.total != null ? `<div class="ny-sum i-alt"><span>${status.ukendte.length ? 'Kendte udgifter pr. person<span class="ny-kilde">plus ukendte udgifter</span>' : "I alt pr. person"}</span><b>${status.ukendte.length ? "ca. " : ""}${belob(status.total)}</b></div>` : "");
}
const forbehold = v => arr(v).length ? `<ul class="ny-ul">${arr(v).map(x => `<li>${vis(x)}</li>`).join("")}</ul>` : "";
const felter = (par) => par.filter(([, v]) => v != null && v !== "").map(([k, v]) => `<div class="d">${lbl(k)}${vis(v)}</div>`).join("");

function planKort(p, i, f) {
  const nat = arr(p.nat_for_nat).filter(n => n && typeof n === "object");
  const datoer = nat.length ? [nat[0].dato, nat.length > 1 ? nat[nat.length - 1].dato : null].filter(Boolean).join(" til ") : "";
  const natHtml = nat.map(n => `<div class="ny-row"><div class="t">${e([n.dato, n.sted].filter(Boolean).join(", ") || "Dag")}</div>
    ${felter([["Kørsel", n.koersel], ["Arbejde", n.arbejde], ["Oplevelse", n.oplevelse], ["Sover", n.overnatning]])}</div>`).join("");
  const book = arr(p.book).filter(b => b && typeof b === "object").map((b, j) => `<div class="ny-row"><div class="t">${j + 1}. ${e(b.hvad || "Book")}</div>
    ${b.hvordan ? `<div class="d">${vis(b.hvordan)}</div>` : ""}${felter([["Senest", b.senest], ["Telefon", b.telefon]])}
    ${ok(b.url || b.booking_url) ? `<div class="ny-links">${a(b.url || b.booking_url, "Åbn", "btn sm")}</div>` : ""}
    ${typeof b.besked === "string" && b.besked.trim() ? `<div class="ny-head" style="margin-top:8px"><div class="d">Besked til udlejeren. Ret [navn], før du sender.</div>
    <button class="btn sm" type="button" data-copy="p${i}-${j}">Kopiér</button></div>
    ${sub("Vis beskeden", 0, `<div class="ny-msg" id="ny-msg-p${i}-${j}">${e(b.besked)}</div>`)}` : ""}</div>`).join("");
  const budget = budgetStatus(p.budget, p.i_alt_pr_person_dkk);
  const under = !budget.ukendte.length && typeof budget.total === "number" && budget.total <= D.maal_pp;
  return `<article class="deal${f && f.ledig ? " ny-tilbud" : ""}" id="ny-p-${e(p.id)}"><div class="body">
    <div class="ny-rank">Plan ${i + 1}</div>
    <div class="prov">${e(p.titel || (f && f.titel) || "Plan")}</div>
    ${f ? `<div class="plat">${e([f.by, landNavn(f)].filter(Boolean).join(", "))} · ${e(TYPE[f.type] || f.type)} · ${e(f.omraade)}</div>` : ""}
    ${f && (harLedig(f) || nye.has(f.id)) ? `<div class="tags">${nyTag(f)}${ledigTag(f)}</div>` : ""}
    <div class="grid">
      <div class="cell ${under ? "ok" : ""}"><div class="k">${budget.ukendte.length ? "Kendte udgifter pr. person" : "I alt pr. person"}</div><div class="v">${budget.ukendte.length ? "ca. " : ""}${belob(budget.total)}${budget.ukendte.length ? " plus ukendte udgifter" : ""}</div></div>
      <div class="cell"><div class="k">Datoer</div><div class="v">${e(datoer || "ukendt")}</div></div>
    </div>
    ${budget.ukendte.length ? `<p class="meta">Ukendte udgifter, ${budget.ukendte.map(e).join(", ")}.</p>` : ""}
    ${p.hvorfor ? `<p class="why">${vis(p.hvorfor)}</p>` : ""}
    ${p.nytaarsaften ? `<div class="ny-row"><div class="t">Nytårsaften</div><div class="d">${vis(p.nytaarsaften)}</div></div>` : ""}
    ${sub("Nat for nat", nat.length, natHtml)}
    ${sub("Budget pr. person", 0, budgetRows(p.budget, p.i_alt_pr_person_dkk))}
    ${sub("Book i denne rækkefølge", arr(p.book).length, book)}
    ${sub("Forbehold", arr(p.forbehold).length, forbehold(p.forbehold))}
    ${f ? `<div class="ny-links">${a(HX(), "Se hele fundet", "btn sm", f.id)}</div>` : ""}
  </div></article>`;
}

function planer(byId) {
  const P = arr(D.planer).filter(p => p && typeof p === "object");
  return P.length ? `<h2 id="ny-s-planer">Fire færdige planer</h2>
  <p class="hint">Valgt blandt bekræftet ledige fund med dokumenteret arbejdsplads og pris nær målet. Planer for to i egen bil fra København. Nat for nat, nytårsaften, budget pr. person og hvad der skal bookes i hvilken rækkefølge. Intet er booket.</p>
  ${P.map((p, i) => planKort(p, i, byId[p.id])).join("")}` : "";
}

function planB() {
  const b = D.planb;
  if (!b || typeof b !== "object" || Array.isArray(b)) return "";
  const c = b.camper && typeof b.camper === "object" ? b.camper : null;
  const rute = arr(b.rute).filter(r => r && typeof r === "object").map(r => `<div class="ny-row"><div class="t">${e(r.sted || "Stop")}</div>
    ${felter([["Nætter", r.naetter], ["Køretid fra forrige", r.koretid_fra_forrige], ["Overnatning", r.overnatning], ["Pris", r.pris]])}
    ${r.hvorfor ? `<div class="d">${vis(r.hvorfor)}</div>` : ""}</div>`).join("");
  const tr = arr(b.transport).filter(t => t && typeof t === "object").map(t => `<div class="ny-row"><div class="t">${e([t.maade, t.straekning].filter(Boolean).join(", ") || "Transport")}</div>
    <div class="d">${lbl("Pris for to")}${belob(t.pris_for_to_dkk)}</div>${felter([["Afgang", t.afgang], ["Tjekket", t.tjekket]])}
    ${ok(t.url) ? `<div class="ny-links">${a(t.url, "Åbn")}</div>` : ""}</div>`).join("");
  const camper = c ? `<div class="ny-row">${felter([["Pris", c.pris], ["Vilkår", c.vilkaar]])}
    ${ok(c.url) ? `<div class="ny-links">${a(c.url, "Se turen hos udlejeren", "btn sm")}</div>` : ""}</div>` : "";
  return `<h2 id="ny-s-planb">Plan B, flyttebil efter nytår</h2>
  <p class="hint">Hvis nytårsturen ikke bliver til noget. En flyttebil efter nytår med rejsen derhen og hjem. Udlejerens ledighed kan ikke ses automatisk, så tjek bookingsiden selv.</p>
  <article class="deal"><div class="body">
    <div class="prov">${e(b.titel || "Plan B")}</div>
    <div class="grid"><div class="cell"><div class="k">I alt pr. person</div><div class="v">${belob(b.i_alt_pr_person_dkk)}</div></div></div>
    ${b.hvorfor ? `<p class="why">${vis(b.hvorfor)}</p>` : ""}
    ${b.datoer ? `<p class="meta">${lbl("Datoer")}${vis(b.datoer)}</p>` : ""}
    ${sub("Rute", arr(b.rute).length, rute)}
    ${sub("Transport", arr(b.transport).length, tr)}
    ${sub("Bilen", 0, camper)}
    ${sub("Budget pr. person", 0, budgetRows(b.budget, b.i_alt_pr_person_dkk))}
    ${sub("Forbehold", arr(b.forbehold).length, forbehold(b.forbehold))}
    <div class="ny-links">${a("#flyttebiler", "Se alle flyttebiler →")}</div>
  </div></article>`;
}

const rows = list => arr(list).map(o => o && typeof o === "object" && !Array.isArray(o) ? `<div class="ny-row">
   <div class="t">${e(o.land || o.sted || o.post || o.navn || o.emne || "")}</div>
   ${Object.entries(o).filter(([k, v]) => v != null && v !== "" && !["land", "sted", "post", "navn", "emne"].includes(k)).map(([k, v]) => `<div class="d">${/^(kilde|url)$/i.test(k)
     ? (ok(v) ? a(v, "Kilde") : lbl("Kilde") + vis(v)) : lbl(paen(k)) + (typeof v === "number" && /dkk|kr|pris/i.test(k) ? kr(v) : vis(v))}</div>`).join("")}</div>`
  : `<div class="ny-row"><div class="d">${vis(o)}</div></div>`).join("");
const minut = t => { const m = String(t ?? "").match(/(\d{1,2})[:.](\d{2})/); return m ? +m[1] * 60 + +m[2] : null; };
const lys = x => { const op = minut(x.solop), ned = minut(x.solned); return op == null || ned == null || ned <= op ? "" : `${Math.floor((ned - op) / 60)} t ${(ned - op) % 60} min lys`; };
const klok = t => String(t ?? "ukendt").replace(/(\d{1,2}):(\d{2})/g, "$1.$2");
const pakTekst = () => `${PAK.filter(x => pakket.has(x)).length} af ${PAK.length} pakket. Afkrydsningen gemmes kun i denne browser.`;

function praktisk() {
  const P = D.praktisk;
  if (!P || typeof P !== "object" || Array.isArray(P)) return "";
  const regler = arr(P.regler).filter(r => r && typeof r === "object");
  const landAf = r => LAND[String(r.land || "").toUpperCase()] || cap(r.land || "Alle lande");
  const orden = ["Danmark", "Sverige", "Norge", "Tyskland"], plads = l => orden.includes(l) ? orden.indexOf(l) : 99;
  const landeR = [...new Set(regler.map(landAf))].sort((x, y) => plads(x) - plads(y) || x.localeCompare(y, "da"));
  const gruppe = l => { const rs = regler.filter(r => landAf(r) === l);
    return [...new Set(rs.map(r => r.kilde || ""))].map(k => { const ks = rs.filter(r => (r.kilde || "") === k), tj = [...new Set(ks.map(r => naar(r.tjekket)).filter(Boolean))];
      return `<div class="ny-row">${ks.map(r => `<div class="t">${e(r.emne || "Regel")}</div><div class="d" style="margin-bottom:6px">${vis(r.tekst)}</div>`).join("")}
        <div class="ny-links">${k ? (ok(k) ? a(k, e(`Kilde, ${host(k)}`)) : `<span>${lbl("Kilde")}${vis(k)}</span>`) : `<span class="lbl">Kilde ikke oplyst</span>`}${tj.length ? `<span class="lbl">Tjekket ${e(tj.join(", "))}</span>` : ""}</div></div>`; }).join(""); };
  PAK = arr(P.pakkeliste).map(x => x && typeof x === "object" ? x.tekst || x.punkt || x.navn : x).filter(x => x != null && x !== "").map(String);
  const sol = arr(P.dagslys).filter(x => x && typeof x === "object");
  const datoer = [...new Set(sol.map(x => x.dato).filter(Boolean))];
  return `<h2 id="ny-s-praktisk">Praktisk for bilturen</h2>
  <p class="hint">Det, en dansk bil skal vide på turen, med kilde og dato for tjekket. Reglerne er samlet pr. land og kilde.${P.tjekket ? ` Samlet ${e(naar(P.tjekket))}.` : ""} Tjek igen tæt på afrejse.</p>
  <div class="list">
    ${landeR.map(l => `<div class="item">${sub(l, regler.filter(r => landAf(r) === l).length, gruppe(l))}</div>`).join("")}
    ${PAK.length ? `<div class="item">${sub("Pakkeliste", PAK.length, `<p class="ny-count" id="ny-pak-n" style="margin:6px 0 4px">${e(pakTekst())}</p><div class="ny-pak">${PAK.map(x => `<label class="ny-todo${pakket.has(x) ? " done" : ""}"><input type="checkbox" data-pak="${e(x)}"${pakket.has(x) ? " checked" : ""}><span class="t">${e(x)}</span></label>`).join("")}</div>`)}</div>` : ""}
    ${sol.length ? `<div class="item"><div class="t">Dagslys${datoer.length === 1 ? ` ${e(naar(datoer[0]))}` : ""}</div>
      <div class="grid">${sol.map(x => `<div class="cell"><div class="k">${e(x.sted || "Sted")}${datoer.length > 1 && x.dato ? `, ${e(naar(x.dato))}` : ""}</div><div class="v">${e(klok(x.solop))} til ${e(klok(x.solned))}</div>${lys(x) ? `<div class="k">${e(lys(x))}</div>` : ""}</div>`).join("")}</div>
      ${sol.some(x => x.kilde) ? `<div class="ny-links">${[...new Set(sol.map(x => x.kilde).filter(Boolean))].map(k => ok(k) ? a(k, "Kilde") : `<span class="lbl">Kilde ${vis(k)}</span>`).join(" ")}</div>` : ""}
      ${P.dagslys_kilde ? `<div class="d">${lbl("Kilde")}${vis(P.dagslys_kilde)}</div>` : ""}</div>` : ""}
    ${P.mad ? `<div class="item">${sub("Mad til fire dage for to", 0, typeof P.mad !== "object" ? `<div class="ny-row"><div class="d">${vis(P.mad)}</div></div>`
      : Array.isArray(P.mad) ? rows(P.mad) : (P.mad.tekst ? `<div class="ny-row"><div class="d">${vis(P.mad.tekst)}</div></div>` : "")
        + Object.values(P.mad).filter(Array.isArray).map(rows).join("")
        + (Object.entries(P.mad).some(([k, v]) => k !== "tekst" && !Array.isArray(v)) ? `<div class="ny-row"><div class="d">${vis(Object.fromEntries(Object.entries(P.mad).filter(([k, v]) => k !== "tekst" && !Array.isArray(v))))}</div></div>` : ""))}</div>` : ""}
  </div>`;
}

function beskeder() {
  BESK = arr(D.praktisk && D.praktisk.beskeder).filter(x => x && typeof x === "object" && x.tekst);
  return BESK.length ? `<h2 id="ny-s-beskeder">Beskeder til udlejere</h2>
  <p class="hint">Færdige beskeder om tre eller fire nætter over nytår. Tryk Kopiér, og sæt teksten ind i udlejerens formular eller mail. Ret [navn], før du sender.</p>
  <div class="list">${BESK.map((x, i) => `<div class="item">
    <div class="ny-head"><div><div class="t">${e(cap(x.sprog || "Besked"))}</div>${x.emne ? `<div class="d">${e(x.emne)}</div>` : ""}</div>
    <button class="btn sm" type="button" data-copy="${i}">Kopiér</button></div>
    ${sub("Vis teksten", 0, `<div class="ny-msg" id="ny-msg-${i}">${e(x.tekst)}</div>`)}</div>`).join("")}</div>` : "";
}

function render() {
  const n = D.noegletal || {}, byId = Object.fromEntries(D.fund.map(f => [f.id, f]));
  const best = (D.bedste || []).map(id => byId[id]).filter(Boolean);
  const opts = (vals, names, alle) => `<option value="">${alle}</option>` + vals.map(v => `<option value="${e(v)}">${e(names[v] || v)}</option>`).join("");
  const landeAlle = [...new Set(D.fund.flatMap(lande))].sort((x, y) => (LAND[x] || x).localeCompare(LAND[y] || y, "da"));
  const typer = [...new Set(D.fund.map(f => f.type))];
  const grupper = KAT.map(k => [k, D.transport.filter(t => t.kategori === k)]).filter(([, l]) => l.length);
  const emner = [...new Set(D.husk.map(h => h.emne))];
  const same = n.tjekket_fra && n.tjekket_til && dag(n.tjekket_fra) === dag(n.tjekket_til);
  const nLedige = D.fund.filter(f => f.ledig).length;
  const sek = {planer: planer(byId), planb: planB(), beskeder: beskeder(), praktisk: praktisk()};
  const hop = [["ny-s-lookout", "Relocation lookout"], ["ny-s-bedste", "Bedste bud"], sek.planer && ["ny-s-planer", "Planer"], sek.planb && ["ny-s-planb", "Plan B"], ["ny-s-alle", "Alle fund"], ["ny-s-todo", "To do"],
    sek.beskeder && ["ny-s-beskeder", "Beskeder"], sek.praktisk && ["ny-s-praktisk", "Praktisk"], ["ny-s-transport", "Transport"], ["ny-s-husk", "Husk"]].filter(Boolean);
  NY.innerHTML = `
  <div class="hero">
    <div class="route"><span class="city">${JAN ? "23. til 31. januar" : "Nytår, alle fund"}</span></div>
    ${nye.size ? `<div class="ny-nytbar"><span><span class="tag ny-nyt">Ny</span> <b>${e(nye.size)} ${nye.size === 1 ? "nyt fund" : "nye fund"}</b> siden dit sidste besøg</span><button class="btn sm" type="button" data-visnye>Vis kun de nye</button></div>` : ""}
    <nav class="ny-hop" aria-label="Hop til">${hop.map(([id, t]) => `<button type="button" data-hop="${id}">${e(t)}</button>`).join("")}</nav>
    <p class="lede">${JAN ? "Ture for to fra København i egen bil med ro til arbejde og en oplevelse, afrejse tidligst 23. januar og hjem senest 31. januar. Bekræftet ledige står først." : "Ture for to fra København med ro til arbejde, oplevelser og lidt nytårsliv. Bekræftet ledige står først, derefter roadtrips og hytter med ro til arbejde. Tidligere fund er reserve."}</p>
    <div class="chips">
      ${JAN ? `<span class="chip">Afrejse tidligst <b>23. jan.</b></span><span class="chip">Hjem senest <b>31. jan.</b></span>` : `<span class="chip">Grundforslag <b>29. dec. til 2. jan.</b></span>
      <span class="chip">Andre datoer fra <b>26. dec. til 4. jan.</b> med nytårsaften</span>`}
      <span class="chip">Mål under <b>${kr(D.maal_pp)}</b> pr. person</span>
      <span class="chip"><b>2 personer</b>, egen bil mulig</span>
    </div>
    <div class="ny-banner">Intet er booket. Ukendte priser og ledighed står som ikke set. Biludgifter er overslag for to. Bekræft ophold, internet og slutpris før booking.</div>
    <div class="stats s4">
      <div class="stat g"><div class="n">${n.billigst ? (n.billigst.overslag ? "ca. " : "") + kr(n.billigst.pris_pp) : "Ukendt"}</div><div class="l">billigste ledige tur pr. person${n.billigst ? `${n.billigst.overslag ? ", overslag" : ""}, ${e(n.billigst.titel)}` : ""}</div></div>
      <div class="stat"><div class="n">${e(n.antal || 0)}</div><div class="l">fund, heraf ${e(nLedige)} bekræftet ledige og ${e(n.antal_tilbud || 0)} mindst ${e(D.tilbud_pct)} % under normalpris</div></div>
      <div class="stat g"><div class="n">${n.stoerst ? kr(n.stoerst.besparelse_pp) : "Ingen"}</div><div class="l">${n.stoerst ? `største besparelse pr. person, ${e(n.stoerst.pct)} %` : "ingen normalpris at sammenligne med endnu"}</div></div>
      <div class="stat"><div class="n sm">${n.tjekket_fra ? e(dag(n.tjekket_fra)) + (same ? "" : ` til ${e(dag(n.tjekket_til))}`) : "Ukendt"}</div><div class="l">priser tjekket${n.tjekket_fra ? `, kl. ${e(kl(n.tjekket_fra))} til ${e(kl(n.tjekket_til))}` : ""}</div></div>
    </div>
  </div>

  <section id="ny-lookout">${lookout()}</section>

  <h2 id="ny-s-bedste">Bedste bud</h2>
  <p class="hint">Bekræftet ledige først, derefter ro til arbejde, oplevelse, nytårsliv med kilde og samlet pris. Optagne ture og ture langt over målet står bagerst. Ukendte priser tæller ikke som billige.</p>
  ${best.length ? `<div class="ny-best">${best.map((f, i) => `<div class="item">
     <div class="ny-rank">Nr. ${i + 1}${f.tilbud ? ", tilbud" : ""}</div>
     <div class="t">${e(f.titel)}</div>
     ${harLedig(f) || nye.has(f.id) ? `<div class="tags" style="margin:2px 0">${nyTag(f)}${ledigTag(f)}</div>` : ""}
     <div class="ny-big">${f.pris_pp != null ? kr(f.pris_pp) : f.pris_est != null ? `ca. ${kr(f.pris_est)}` : "Pris ukendt"}<span class="lbl" style="margin-left:6px">pr. person${f.pris_pp == null && f.pris_est != null ? ", overslag" : ""}</span></div>
     <div class="d">${f.besparelse_pp ? `Normalt ${kr(f.normal_pp)}, du sparer ${kr(f.besparelse_pp)} (${e(f.besparelse_pct)} %)` : f.normal_pp != null ? "Almindelig pris, intet tilbud" : "Ingen normalpris at sammenligne med"}</div>
     <div class="d">${e(f.begrundelse)}</div>
     ${f.tjek_selv ? `<div class="ny-tjek">${lbl(tjekLbl(f))}${(f.tjek_noter || []).map(x => `<div>${e(x)}</div>`).join("")}</div>` : ""}
     <div class="ny-links">${a(HX(), "Se hele fundet", "btn sm", f.id)}${arr(D.planer).some(p => p && p.id === f.id) ? `<button type="button" class="btn sm" data-hop="ny-p-${e(f.id)}">Se planen</button>` : ""}</div></div>`).join("")}</div>` : `<div class="empty">Ingen fund endnu.</div>`}

  ${sek.planer}
  ${sek.planb}

  <h2 id="ny-s-alle">Alle fund</h2>
  <p class="hint">Ét kort pr. mulighed. Tryk på stjernen for at gemme et fund til senere. Detaljerne er foldet sammen.</p>
  <div class="ny-bar" role="group" aria-label="Til at gennemgå">
    <span class="lbl">Til at gennemgå</span>
    <select data-f="land" aria-label="Land">${opts(landeAlle, LAND, "Alle lande")}</select>
    <select data-f="type" aria-label="Type">${opts(typer, TYPE, "Alle typer")}</select>
    <select data-f="sort" aria-label="Sortering"><option value="anbefalet">Anbefalet</option><option value="pris">Pris, laveste først</option><option value="besparelse">Besparelse, størst først</option><option value="ro">Ro til arbejde, bedst først</option><option value="oplevelse">Oplevelse, bedst først</option><option value="koretid">Køretid fra København, kortest først</option><option value="km">Antal km, færrest først</option><option value="vurdering">Vurdering, højest først</option></select>
    <label><input type="checkbox" data-f="ledige"> ${JAN ? "Kun ledige i perioden" : "Kun ledige i nytårsugen"}</label>
    ${nye.size ? `<label><input type="checkbox" data-f="nye"> Kun nye</label>` : ""}
    <label><input type="checkbox" data-f="roadtrips"> Kun roadtrips</label>
    <label><input type="checkbox" data-f="tilbud"> Kun mindst ${e(D.tilbud_pct)} % under normalpris</label>
    <label><input type="checkbox" data-f="gemte"> Kun gemte</label>
  </div>
  <p class="hint">Vælg flere aktiviteter for at se fund med mindst én af dem. Antallene følger de øvrige filtre. Kilometer er hele bilturen.</p>
  <div class="ny-akt" id="ny-aktiviteter" role="group" aria-label="Aktiviteter"></div>
  <p class="ny-count" id="ny-count" aria-live="polite"></p>
  <div id="ny-list"></div>

  <h2 id="ny-s-transport">Transport samlet</h2>
  <p class="hint">Al transport fra fundene, delt op efter måde. Priser er for to tur retur. Egen bil er regnet med brændstof, broer og færger, og prisen pr. person er delt på to.</p>
  <div class="list">
    <div class="item"><div class="t">${a("#flyttebiler", "Flyttebiler omkring nytår →")}</div><div class="d">Gratis eller næsten gratis flyttebiler til og fra Danmark står på den anden fane på denne side.</div></div>
    ${grupper.map(([k, l]) => `<div class="item">${sub(k, l.length, l.map(transportRow).join(""))}</div>`).join("") || `<div class="empty">Ingen transport skrevet endnu.</div>`}
  </div>

  <h2 id="ny-s-todo">To do</h2>
  <p class="hint">Det, der skal bookes for de tre bedste bud og dem, du har gemt. Tilbud, hvor pladsen skal tjekkes, står øverst, og resten er sorteret efter frist. Afkrydsningen gemmes kun i denne browser.</p>
  <div class="ny-bar"><label><input type="checkbox" data-t="alle"> Vis for alle fund</label></div>
  <div id="ny-todo"></div>

  ${sek.beskeder}
  ${sek.praktisk}

  <h2 id="ny-s-husk">Husk</h2>
  <p class="hint">Faldgruber fundet undervejs, med kilde. Tjek åbningstider igen tæt på afrejse.</p>
  ${emner.map(em => `<h3 class="ny-h3">${e(em)}</h3><div class="list">${D.husk.filter(h => h.emne === em).map(h => `<div class="item">
     <div class="d" style="margin:0">${e(h.tekst)}</div>
     <div class="tags">${h.sted ? `<span class="tag">${e(h.sted)}</span>` : ""}${ok(h.url) ? a(h.url, "Kilde", "tag") : ""}${arr(h.kilder).map(u => a(u, "Flere kilder", "tag")).join("")}</div></div>`).join("")}</div>`).join("") || `<div class="empty">Ingen faldgruber skrevet endnu.</div>`}
  <h3 class="ny-h3">Det siger unge selv</h3>
  <div class="list">${D.unge_siger.map(u => `<div class="item"><div class="d" style="margin:0">${e(u.tekst)}</div>
     <div class="tags">${u.kilde ? `<span class="tag">${e(u.kilde)}</span>` : ""}${ok(u.url) ? a(u.url, "Åbn", "tag") : ""}</div></div>`).join("") || `<div class="empty">Intet fundet endnu.</div>`}</div>

  ${D.droppet.length ? `<details class="fold"><summary><span class="fh2">Fravalgt</span><span class="cnt">${e(D.droppet.length)}</span></summary>
    <p class="hint">Det, der blev undersøgt og droppet, og hvorfor.</p>
    <div class="list">${D.droppet.map(x => `<div class="item"><div class="t">${e(x.navn)}</div><div class="d">${e(x.grund || "Ingen grund skrevet.")}</div>
    <div class="tags"><span class="tag">${e(x.omraade)}</span></div></div>`).join("")}</div></details>` : ""}

  <h2>Tidligere rapport</h2>
  <div class="list"><div class="item"><div class="t">${a("https://github.com/Karstenskj/ture/blob/main/noter/2026-11-billig-arbejdstur-jan-mar.md", "Billige arbejdsture i januar til marts →")}</div>
  <div class="d">Den første rapport, uden nytår.</div></div></div>

  <footer>Fundene er samlet ${e(tid(D.bygget))}. Alle tider er dansk tid. ${e((D.omraader || []).map(o => `${o.omraade} ${o.fundet ? o.antal : "mangler"}`).join(", "))}.<br>
  Kroner er omregnet med ECB's referencekurser fra 27. nov. 2026, fx 1 euro = 7,4737 kr.<br>
  Alle priser, datoer og åbningstider skal bekræftes hos udbyderen, før der bookes.</footer>`;
  NY.querySelectorAll("[data-f]").forEach(el => { if (el.type === "checkbox") el.checked = S[el.dataset.f]; else el.value = S[el.dataset.f]; });
  liste(); todo();
}

NY.addEventListener("change", ev => {
  const t = ev.target;
  if (t.dataset.f) { S[t.dataset.f] = t.type === "checkbox" ? t.checked : t.value; liste(); }
  if (t.dataset.t) { S.alle = t.checked; todo(); }
  if (t.dataset.todo) { t.checked ? done.add(t.dataset.todo) : done.delete(t.dataset.todo); store.set("nytaar-todo", done); todo(); }
  if (t.dataset.pak != null) {
    t.checked ? pakket.add(t.dataset.pak) : pakket.delete(t.dataset.pak); store.set("nytaar-pakket", pakket);
    t.closest("label").classList.toggle("done", t.checked);
    const el = document.getElementById("ny-pak-n"); if (el) el.textContent = pakTekst();
  }
});
NY.addEventListener("click", ev => {
  const ak = ev.target.closest("[data-akt]");
  if (ak) {
    const id = ak.dataset.akt;
    if (id === "alle") S.aktiviteter.clear();
    else S.aktiviteter.has(id) ? S.aktiviteter.delete(id) : S.aktiviteter.add(id);
    store.set(aktivitetKey(), S.aktiviteter); liste();
    NY.querySelector(`[data-akt="${id}"]`)?.focus(); return;
  }
  const c = ev.target.closest("[data-copy]");
  if (c) {
    const box = document.getElementById("ny-msg-" + c.dataset.copy), tekst = box ? box.textContent : "";   // beskeder og planernes beskeder
    const marker = () => {   // Kan teksten ikke kopieres, markeres den, så den kan kopieres i hånden.
      const d = box && box.closest("details"); if (d) d.open = true;
      try { const r = document.createRange(); r.selectNodeContents(box); const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r); } catch (_) {}
      c.textContent = "Markeret, kopiér selv";
    };
    try { navigator.clipboard.writeText(tekst).then(() => { c.textContent = "Kopieret"; setTimeout(() => { c.textContent = "Kopiér"; }, 2500); }, marker); }
    catch (_) { marker(); }
    return;
  }
  const h = ev.target.closest("[data-hop]");
  if (h) { const el = document.getElementById(h.dataset.hop); if (el) el.scrollIntoView({behavior: "smooth", block: "start"}); return; }
  if (ev.target.closest("[data-visnye]")) {
    S.nye = true; const cb = NY.querySelector('input[data-f="nye"]'); if (cb) cb.checked = true;
    liste(); document.getElementById("ny-s-alle").scrollIntoView({behavior: "smooth", block: "start"}); return;
  }
  const s = ev.target.closest("[data-star]");
  if (s) {
    const id = s.dataset.star;
    stars.has(id) ? stars.delete(id) : stars.add(id);
    store.set("nytaar-gemt", stars);
    s.setAttribute("aria-pressed", stars.has(id)); s.textContent = stars.has(id) ? "★" : "☆";
    if (S.gemte) liste();
    todo();
    return;
  }
  const g = ev.target.closest("[data-goto]");
  if (g) {
    ev.preventDefault();
    let el = document.getElementById("ny-f-" + g.dataset.goto);
    if (!el) {
      Object.assign(S, {land: "", type: "", roadtrips: false, tilbud: false, gemte: false, ledige: false, nye: false});
      S.aktiviteter.clear(); store.set(aktivitetKey(), S.aktiviteter);
      NY.querySelectorAll(".ny-bar select:not([data-f=sort])").forEach(x => x.value = "");
      NY.querySelectorAll(".ny-bar input[data-f]").forEach(x => x.checked = false);
      liste(); el = document.getElementById("ny-f-" + g.dataset.goto);
    }
    if (el) { el.querySelectorAll("details.sub").forEach((d, i) => { if (i < 1) d.open = true; }); el.scrollIntoView({behavior: "smooth", block: "start"}); }
  }
});

// Robotten vurderer perioderne. Vis kun opslag, som robotten har knyttet til den åbne fane.
const periodeDeals = (robot, id) => arr(robot.deals).filter(d => arr(d.periods).includes(id));
const robotTekst = s => String(s ?? "").split(/(https?:\/\/[^\s"'<>]+)/i).map((p, i) => i % 2 ? p : p
  .replace(/\b(\d{4}-\d{2}-\d{2})(T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})?)?\b/g, (_, d, t) => tid(d + (t || "")) || "ukendt")
  .replace(/(\d{1,2}):(\d{2})/g, "$1.$2").replace(/:\s*/g, ", ").replace(/[–—]/g, " til ")).join("");

function relocationKort(d) {
  const av = d.availability || {};
  const dom = {passer: "Passer", ukendt: "Mangler tjek", naesten: "Næsten"};
  const prisDag = tal(d.pricePerDay) == null ? "Dagspris ukendt" : `${d.pricePerDay} ${d.currency || "valuta ukendt"} pr. dag`;
  const alder = d.minAge == null ? "Tjek aldersgrænsen" : `Mindst ${d.minAge} år`;
  const felt = (navn, tekst) => `<div class="d">${lbl(navn)}${e(robotTekst(tekst))}</div>`;
  return `<article class="item">
    <div class="t">${e(robotTekst(d.route || [d.pickupCity, d.dropoffCity].filter(Boolean).join(" til ") || "Rute ukendt"))}</div>
    <div class="tags"><span class="tag">${e(dom[d.fit] || "Mangler tjek")}</span><span class="tag">${e(d.provider || d.platform || "Udlejer ukendt")}</span></div>
    ${felt("Datoer", av.from || av.to ? `${dag(av.from) || "ukendt"} til ${dag(av.to) || "ukendt"}` : "Afhentningsdatoer ukendte")}
    ${av.detail ? felt("Afhentning", av.detail) : ""}
    ${d.yourPlan ? felt("Mulig plan", d.yourPlan) : ""}
    ${felt("Pris", prisDag + (tal(d.pricePerDayDKK) != null ? `, ca. ${Math.round(d.pricePerDayDKK)} kr. pr. dag` : ""))}
    ${d.price ? felt("Prisvilkår", d.price) : ""}${d.totalCost ? felt("Samlet pris", d.totalCost) : ""}
    ${felt("Alderskrav", alder + (d.licenseYears != null ? `, kørekort i mindst ${d.licenseYears} år` : ""))}
    ${d.minAgeNote ? felt("Førerkrav", d.minAgeNote) : ""}
    ${felt("Vurdering", d.fitReason || "Mangler begrundelse")}
    <div class="ny-links">${a(d.url, "Se opslaget")}</div>
  </article>`;
}

function lookout() {
  const titel = `<h2 id="ny-s-lookout">Relocation lookout</h2>`;
  if (!ROBOT) return titel + `<div class="err">Robotdata kunne ikke hentes. ${e(robotFejl)} ${a("#flyttebiler", "Se Flyttebiler")}</div>`;
  const id = JAN ? "januar" : "nytaar";
  const per = arr(ROBOT.window?.windows).find(w => w.id === id);
  if (!per) return titel + `<div class="empty">Robotten har ikke et afhentningsvindue for denne periode. Sidst tjekket ${e(tid(ROBOT.updated) || "ukendt")} dansk tid.</div>`;
  const ds = periodeDeals(ROBOT, id);
  const gruppe = (fit, navn) => {
    const fund = ds.filter(d => d.fit === fit).sort((x, y) => cmp(tal(x.pricePerDayDKK), tal(y.pricePerDayDKK)));
    return `<h3 class="ny-h3">${e(navn)} (${e(fund.length)})</h3><div class="list">${fund.length ? fund.map(relocationKort).join("") : `<div class="empty">Ingen lige nu.</div>`}</div>`;
  };
  const passer = ds.some(d => d.fit === "passer");
  const monstre = JAN ? arr(D.biler?.moenstre) : arr(ROBOT.patterns);
  const baggrund = monstre.map(m => `<div class="item"><div class="t">${e(robotTekst(m.title))}</div><div class="d">${e(robotTekst(m.text))}</div>
    <div class="ny-links">${a(m.url, "Kilde")}${m.checked ? `<span>Tjekket ${e(tid(m.checked) || "ukendt")}</span>` : ""}</div></div>`).join("");
  const betydning = {høj: 0, middel: 1, lav: 2};
  const manuel = arr(ROBOT.manualCheck).slice().sort((x, y) => (betydning[x.impact] ?? 3) - (betydning[y.impact] ?? 3));
  return titel + `<p class="hint">Afhentning ${e(dag(per.pickupFrom).replace(/\.$/, ""))} til ${e(dag(per.pickupTo).replace(/\.$/, ""))}. Kun opslag for denne periode.</p>
    <div class="ny-banner"><b>Sidst tjekket ${e(tid(ROBOT.updated) || "ukendt")} dansk tid.</b> ${ROBOT.stopped ? "Robotten er stoppet." : "Robotten tjekker hver tredje time."}</div>
    ${gruppe("passer", "Passer")}${gruppe("ukendt", "Mangler tjek")}${gruppe("naesten", "Næsten")}
    <p class="hint">${e(ds.filter(d => d.fit === "nej").length)} opslag opfylder ikke kravene i perioden.</p>
    ${!passer ? `<div class="empty">${e(JAN ? "Ingen bekræftet passende flyttebil til slutningen af januar. " + (D.biler?.status || "Robotten har endnu ingen passende opslag.") : "Ingen bekræftet passende flyttebil til nytår. Udlejerne lægger ofte biler op med kort varsel.")}</div>` : ""}
    ${baggrund ? sub("Hvornår kommer bilerne", monstre.length, `<div class="list">${baggrund}</div>`) : ""}
    ${!JAN && D.planb ? `<p class="hint"><button type="button" class="btn sm" data-hop="ny-s-planb">Se også Plan B</button> Tjek planen og de manuelle bookinglinks.</p>` : ""}
    <h3 class="ny-h3">Disse sider skal du selv tjekke</h3>
    <p class="hint">Høj betydning står først. Vejledninger kan nævne andre datoer. Brug afhentningsperioden ovenfor.</p>
    <div class="list">${manuel.map(m => `<div class="item"><div class="t">${a(m.url, e(robotTekst(m.name))) || e(robotTekst(m.name))}</div>
      <div class="tags"><span class="tag">${e(m.impact || "Ukendt")} betydning</span></div>
      <div class="d">${e(robotTekst(m.reason))}</div><div class="d">${txt(robotTekst(m.workaround))}</div></div>`).join("") || `<div class="empty">Ingen manuelle sider oplyst.</div>`}</div>`;
}

window.nytaarStart = (fil) => {
  const j = fil === "januar.json", forespoergsel = ++hentning;
  JAN = j; FIL = j ? "januar.json" : "nytaar.json";
  const valgtFil = FIL;
  sete = store.raw(j ? "januar-sete" : "nytaar-sete");
  S.aktiviteter = new Set([...store.get(aktivitetKey())].filter(id => AKT[id] && (!j || id !== "fest")));
  NY.innerHTML = `<div class="empty">Henter fund og flyttebiler.</div>`;
  const hent = sti => fetch(sti + "?t=" + Date.now(), {cache: "no-store"}).then(r => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); });
  return Promise.allSettled([hent(valgtFil), hent("data.json")]).then(([fund, robot]) => {
    // Et sent svar fra en anden periode må ikke overskrive den åbne fane.
    if (forespoergsel !== hentning) return;
    if (fund.status === "rejected") {
      NY.innerHTML = `<div class="err">Kunne ikke hente ${e(valgtFil)}. ${e(fund.reason.message)}</div>`; return;
    }
    D = fund.value;
    ROBOT = robot.status === "fulfilled" ? robot.value : null;
    robotFejl = robot.status === "rejected" ? robot.reason.message : "";
    const ids = arr(D.fund).map(f => f.id), set_ = new Set(sete || []);
    nye = new Set(sete ? ids.filter(id => !set_.has(id)) : []);
    store.set(JAN ? "januar-sete" : "nytaar-sete", [...new Set([...set_, ...ids])].slice(-2000));
    render();
  });
};
})();
