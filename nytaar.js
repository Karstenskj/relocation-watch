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
@media(max-width:560px){.stats.s4{grid-template-columns:1fr 1fr}.ny-pc{grid-template-columns:1fr}.ny-bar select{flex:1 1 140px}}
`;
document.head.appendChild(css);

const e = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const ok = u => typeof u === "string" && /^https?:\/\/[^\s"'<>]+$/i.test(u.trim()) ? u.trim() : null;
const a = (u, html, cls, goto) => {
  const intern = u === "#nytaar" || u === "#flyttebiler";
  const href = intern ? u : ok(u);
  return href ? `<a${cls ? ` class="${e(cls)}"` : ""} href="${e(href)}"${intern ? "" : ' target="_blank" rel="noopener"'}${goto ? ` data-goto="${e(goto)}"` : ""}>${html}</a>` : "";
};
const kr = n => n == null ? "ukendt" : e(`${Math.round(n).toLocaleString("da-DK")} kr.`);
const tid = iso => iso ? new Date(iso).toLocaleString("da-DK", {day: "numeric", month: "short", hour: "2-digit", minute: "2-digit"}) : "";
const dag = iso => iso ? new Date(iso + (iso.length === 10 ? "T12:00:00" : "")).toLocaleDateString("da-DK", {day: "numeric", month: "short"}) : "";
const kl = iso => iso ? new Date(iso).toLocaleTimeString("da-DK", {hour: "2-digit", minute: "2-digit"}) : "";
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
  get(k) { try { return new Set(JSON.parse(localStorage.getItem(k) || "[]")); } catch (_) { return new Set(); } },
  set(k, s) { try { localStorage.setItem(k, JSON.stringify([...s])); } catch (_) {} }
};
const stars = store.get("nytaar-gemt"), done = store.get("nytaar-todo");
const S = {land: "", type: "", roadtrips: false, tilbud: false, gemte: false, sort: "anbefalet", alle: false};
let D = null, started = false;

const lbl = t => `<span class="lbl">${e(t)}</span>`;
const tekst = (k, titel) => k && k.tekst ? `<div class="ny-row"><div class="t">${e(titel)}</div><div class="d">${e(k.tekst)}</div>
  ${k.kilde ? `<div class="ny-links">${a(k.kilde, "Kilde")}</div>` : k.kilde_tekst ? `<div class="d">Kilde ${e(k.kilde_tekst)}</div>` : ""}</div>` : "";
const sub = (titel, n, html) => html ? `<details class="sub"><summary><span>${e(titel)}${n ? ` (${e(n)})` : ""}</span></summary>${html}</details>` : "";
const ledig = s => /^udsolgt/i.test(s) ? "warn" : /^ledig/i.test(s) ? "good" : "";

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
  return `<div class="grid">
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
     <div class="d">${lbl("Pris")}${o.pris_dkk_for_to != null ? `${kr(o.pris_dkk_for_to)} for to, ${kr(o.pris_dkk_pp)} pr. person` : "ukendt"}${o.pris_total != null && o.valuta ? ` (${e(o.pris_total.toLocaleString("da-DK"))} ${e(o.valuta)})` : ""}</div>
     <div class="tags"><span class="tag ${ledig(o.ledighed)}">${e(o.ledighed)}</span><span class="tag">Tjekket ${e(tid(o.tjekket_iso) || o.tjekket || "ukendt")}</span>${o.kilde ? `<span class="tag">${e(o.kilde)}</span>` : ""}</div>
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
     <div class="tags">${badge}${reserve}${f.under_maal ? `<span class="tag good">Under ${kr(D.maal_pp)} pr. person</span>` : ""}${f.frist ? `<span class="tag warn">Frist ${e(dag(f.frist))}</span>` : ""}</div>
   </div><button class="ny-star" type="button" data-star="${e(f.id)}" aria-pressed="${st}" aria-label="Gem til senere" title="Gem til senere">${st ? "★" : "☆"}</button></div>
   ${f.tjek_selv ? `<div class="ny-tjek">${lbl("Tjek selv, om der er plads")}${(f.tjek_noter || []).map(x => `<div>${e(x)}</div>`).join("")}</div>` : ""}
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
   ${t.fund ? `<div class="d">${lbl("Til")}${a("#nytaar", e(t.fund), "", t.fund_id)}</div>` : ""}
   <div class="d">${lbl("Pris")}${t.pris_for_to != null ? `${kr(t.pris_for_to)} for to tur retur, ${kr(t.pris_pp)} pr. person` : "ukendt"}</div>
   ${t.afgang ? `<div class="d">${lbl("Afgang")}${e(t.afgang)}</div>` : ""}
   <div class="d">${lbl("Tjekket")}${e(tid(t.tjekket_iso) || t.tjekket || "ukendt")}</div>
   ${t.note ? `<div class="d">${e(t.note)}</div>` : ""}
   ${ok(t.url) ? `<div class="ny-links">${a(t.url, "Åbn")}</div>` : ""}</div>`;
}

function liste() {
  let fs = D.fund.filter(f => (!S.land || lande(f).includes(S.land)) && (!S.type || f.type === S.type) && (!S.roadtrips || roadtrip(f)) && (!S.tilbud || f.tilbud) && (!S.gemte || stars.has(f.id)));
  const pris = f => f.pris_pp ?? f.pris_est ?? 9e9;
  const by = {
    anbefalet: () => 0,
    pris: (x, y) => pris(x) - pris(y),
    besparelse: (x, y) => ((y.besparelse_pct || 0) - (x.besparelse_pct || 0)) || ((y.besparelse_pp || 0) - (x.besparelse_pp || 0)) || pris(x) - pris(y),
    vurdering: (x, y) => ((y.vurdering || 0) - (x.vurdering || 0)) || pris(x) - pris(y)
  }[S.sort];
  fs = [...fs].sort(by);
  document.getElementById("ny-count").textContent = `Viser ${fs.length} af ${D.fund.length} fund.`;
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

function render() {
  const n = D.noegletal || {}, byId = Object.fromEntries(D.fund.map(f => [f.id, f]));
  const best = (D.bedste || []).map(id => byId[id]).filter(Boolean);
  const opts = (vals, names, alle) => `<option value="">${alle}</option>` + vals.map(v => `<option value="${e(v)}">${e(names[v] || v)}</option>`).join("");
  const landeAlle = [...new Set(D.fund.flatMap(lande))].sort((x, y) => (LAND[x] || x).localeCompare(LAND[y] || y, "da"));
  const typer = [...new Set(D.fund.map(f => f.type))];
  const grupper = KAT.map(k => [k, D.transport.filter(t => t.kategori === k)]).filter(([, l]) => l.length);
  const emner = [...new Set(D.husk.map(h => h.emne))];
  const same = n.tjekket_fra && n.tjekket_til && dag(n.tjekket_fra) === dag(n.tjekket_til);
  NY.innerHTML = `
  <div class="hero">
    <div class="route"><span class="city">Nytår, alle fund</span></div>
    <p class="lede">Ture for to fra København med ro til arbejde, oplevelser og lidt nytårsliv. Roadtrips og hytter står først. Tidligere fund er reserve.</p>
    <div class="chips">
      <span class="chip">Grundforslag <b>29. dec. til 2. jan.</b></span>
      <span class="chip">Andre datoer fra <b>26. dec. til 4. jan.</b> med nytårsaften</span>
      <span class="chip">Mål under <b>${kr(D.maal_pp)}</b> pr. person</span>
      <span class="chip"><b>2 personer</b>, egen bil mulig</span>
    </div>
    <div class="ny-banner">Intet er booket. Ukendte priser og ledighed står som ikke set. Biludgifter er overslag for to. Bekræft ophold, internet og slutpris før booking.</div>
    <div class="stats s4">
      <div class="stat g"><div class="n">${n.billigst ? kr(n.billigst.pris_pp) : "Ukendt"}</div><div class="l">billigste tur pr. person${n.billigst ? `, ${e(n.billigst.titel)}` : ""}</div></div>
      <div class="stat"><div class="n">${e(n.antal || 0)}</div><div class="l">fund, heraf ${e(n.antal_tilbud || 0)} mindst ${e(D.tilbud_pct)} % under normalpris</div></div>
      <div class="stat g"><div class="n">${n.stoerst ? kr(n.stoerst.besparelse_pp) : "Ingen"}</div><div class="l">${n.stoerst ? `største besparelse pr. person, ${e(n.stoerst.pct)} %` : "ingen normalpris at sammenligne med endnu"}</div></div>
      <div class="stat"><div class="n sm">${n.tjekket_fra ? e(dag(n.tjekket_fra)) + (same ? "" : ` til ${e(dag(n.tjekket_til))}`) : "Ukendt"}</div><div class="l">priser tjekket${n.tjekket_fra ? `, kl. ${e(kl(n.tjekket_fra))} til ${e(kl(n.tjekket_til))}` : ""}</div></div>
    </div>
  </div>

  <h2>Bedste bud</h2>
  <p class="hint">Ro til arbejde først, derefter oplevelse, nytårsliv med kilde og samlet pris. Ukendte priser tæller ikke som billige.</p>
  ${best.length ? `<div class="ny-best">${best.map((f, i) => `<div class="item">
     <div class="ny-rank">Nr. ${i + 1}${f.tilbud ? ", tilbud" : ""}</div>
     <div class="t">${e(f.titel)}</div>
     <div class="ny-big">${f.pris_pp != null ? kr(f.pris_pp) : f.pris_est != null ? `ca. ${kr(f.pris_est)}` : "Pris ukendt"}<span class="lbl" style="margin-left:6px">pr. person${f.pris_pp == null && f.pris_est != null ? ", overslag" : ""}</span></div>
     <div class="d">${f.besparelse_pp ? `Normalt ${kr(f.normal_pp)}, du sparer ${kr(f.besparelse_pp)} (${e(f.besparelse_pct)} %)` : f.normal_pp != null ? "Almindelig pris, intet tilbud" : "Ingen normalpris at sammenligne med"}</div>
     <div class="d">${e(f.begrundelse)}</div>
     ${f.tjek_selv ? `<div class="ny-tjek">${lbl("Tjek selv, om der er plads")}${(f.tjek_noter || []).map(x => `<div>${e(x)}</div>`).join("")}</div>` : ""}
     <div class="ny-links">${a("#nytaar", "Se hele fundet", "btn sm", f.id)}</div></div>`).join("")}</div>` : `<div class="empty">Ingen fund endnu.</div>`}

  <h2>Alle fund</h2>
  <p class="hint">Ét kort pr. mulighed. Tryk på stjernen for at gemme et fund til senere. Detaljerne er foldet sammen.</p>
  <div class="ny-bar" role="group" aria-label="Til at gennemgå">
    <span class="lbl">Til at gennemgå</span>
    <select data-f="land" aria-label="Land">${opts(landeAlle, LAND, "Alle lande")}</select>
    <select data-f="type" aria-label="Type">${opts(typer, TYPE, "Alle typer")}</select>
    <select data-f="sort" aria-label="Sortering"><option value="anbefalet">Arbejdsro først</option><option value="besparelse">Sortér efter besparelse</option><option value="pris">Sortér efter pris</option><option value="vurdering">Sortér efter vurdering</option></select>
    <label><input type="checkbox" data-f="roadtrips"> Kun roadtrips</label>
    <label><input type="checkbox" data-f="tilbud"> Kun mindst ${e(D.tilbud_pct)} % under normalpris</label>
    <label><input type="checkbox" data-f="gemte"> Kun gemte</label>
  </div>
  <p class="ny-count" id="ny-count"></p>
  <div id="ny-list"></div>

  <h2>Transport samlet</h2>
  <p class="hint">Al transport fra fundene, delt op efter måde. Priser er for to tur retur. Egen bil er regnet med brændstof, broer og færger, og prisen pr. person er delt på to.</p>
  <div class="list">
    <div class="item"><div class="t">${a("#flyttebiler", "Flyttebiler omkring nytår →")}</div><div class="d">Gratis eller næsten gratis flyttebiler til og fra Danmark står på den anden fane på denne side.</div></div>
    ${grupper.map(([k, l]) => `<div class="item">${sub(k, l.length, l.map(transportRow).join(""))}</div>`).join("") || `<div class="empty">Ingen transport skrevet endnu.</div>`}
  </div>

  <h2>To do</h2>
  <p class="hint">Det, der skal bookes for de tre bedste bud og dem, du har gemt. Tilbud, hvor pladsen skal tjekkes, står øverst, og resten er sorteret efter frist. Afkrydsningen gemmes kun i denne browser.</p>
  <div class="ny-bar"><label><input type="checkbox" data-t="alle"> Vis for alle fund</label></div>
  <div id="ny-todo"></div>

  <h2>Husk</h2>
  <p class="hint">Faldgruber fundet undervejs, med kilde. Tjek åbningstider igen tæt på afrejse.</p>
  ${emner.map(em => `<h3 class="ny-h3">${e(em)}</h3><div class="list">${D.husk.filter(h => h.emne === em).map(h => `<div class="item">
     <div class="d" style="margin:0">${e(h.tekst)}</div>
     <div class="tags">${h.sted ? `<span class="tag">${e(h.sted)}</span>` : ""}${ok(h.url) ? a(h.url, "Kilde", "tag") : ""}</div></div>`).join("")}</div>`).join("") || `<div class="empty">Ingen faldgruber skrevet endnu.</div>`}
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

  <footer>Fundene er samlet ${e(tid(D.bygget))}. ${e((D.omraader || []).map(o => `${o.omraade} ${o.fundet ? o.antal : "mangler"}`).join(", "))}.<br>
  Kroner er omregnet med ECB's referencekurser fra 27. nov. 2026, fx 1 euro = 7,4737 kr.<br>
  Alle priser, datoer og åbningstider skal bekræftes hos udbyderen, før der bookes.</footer>`;
  NY.querySelector('[data-f="sort"]').value = S.sort;
  liste(); todo();
}

NY.addEventListener("change", ev => {
  const t = ev.target;
  if (t.dataset.f) { S[t.dataset.f] = t.type === "checkbox" ? t.checked : t.value; liste(); }
  if (t.dataset.t) { S.alle = t.checked; todo(); }
  if (t.dataset.todo) { t.checked ? done.add(t.dataset.todo) : done.delete(t.dataset.todo); store.set("nytaar-todo", done); todo(); }
});
NY.addEventListener("click", ev => {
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
      Object.assign(S, {land: "", type: "", roadtrips: false, tilbud: false, gemte: false});
      NY.querySelectorAll(".ny-bar select:not([data-f=sort])").forEach(x => x.value = "");
      NY.querySelectorAll(".ny-bar input[data-f]").forEach(x => x.checked = false);
      liste(); el = document.getElementById("ny-f-" + g.dataset.goto);
    }
    if (el) { el.querySelectorAll("details.sub").forEach((d, i) => { if (i < 1) d.open = true; }); el.scrollIntoView({behavior: "smooth", block: "start"}); }
  }
});

window.nytaarStart = () => {
  if (started) return;
  started = true;
  fetch("nytaar.json?t=" + Date.now()).then(r => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
    .then(d => { D = d; render(); })
    .catch(err => { started = false; NY.innerHTML = `<div class="err" style="margin-top:30px">Kunne ikke hente nytaar.json. ${e(err.message)}</div>`; });
};
})();
