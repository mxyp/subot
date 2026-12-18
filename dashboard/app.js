"use strict";
const $ = selector => document.querySelector(selector);
const main = $("main"), dialog = $("dialog");

// Texts are written in Italian; English replaces them when selected.
const english = {
  "Osservatorio annunci":"Listing monitor", "Lingua":"Language", "Subot · Dashboard locale":"Subot · Local dashboard",
  "Chiudi notifica":"Close notice", "Verifica…":"Checking…",
  "Avvia bot":"Start bot", "Riavvia bot":"Restart bot", "Ferma bot":"Stop bot",
  "Dashboard":"Dashboard", "Annunci":"Listings", "Ricerche":"Searches", "Regole AI":"AI rules", "Impostazioni":"Settings",
  "Notificato":"Notified", "Scartato":"Rejected", "In coda":"Queued", "In elaborazione":"Processing",
  "Errore":"Error", "Prima scansione":"First scan",
  "Richiesta non riuscita.":"Request failed.",
  "Dashboard non raggiungibile. Verifica il servizio locale.":"Dashboard unreachable. Check the local service.",
  "Nessun annuncio da mostrare.":"No listings to show.",
  "Scartato dal filtro AI. Subot registra solo l’esito della valutazione.":"Rejected by the AI filter. Subot only records the outcome of the evaluation.",
  "Già presente al primo controllo. Nessuna notifica prevista.":"Already present at the first check. No notification will be sent.",
  "Notifica inviata.":"Notification sent.", "Elaborazione in corso.":"Processing.",
  "In attesa di elaborazione.":"Waiting to be processed.",
  "Elaborazione non riuscita. Consulta i log del bot.":"Processing failed. Check the bot logs.",
  "tentativi":"attempts", "Chiudi":"Close", "Apri su":"Open on",
  "Annunci negli ultimi sette giorni":"Listings in the last seven days", "annunci":"listings", "Oggi":"Today",
  "Annunci totali":"Total listings", "Notificati":"Notified", "Scartati dall’AI":"Rejected by AI",
  "Ultimo controllo":"Last check", "Nessun controllo registrato":"No checks recorded",
  "Ricerche con errori":"Searches with errors", "Ultimi controlli riusciti":"Last checks succeeded",
  "Controlli da completare":"Checks pending", "Errori":"Errors",
  "Annunci trovati":"Listings found", "Ultimi 7 giorni":"Last 7 days", "Marketplace":"Marketplaces",
  "Intero archivio":"Whole archive", "Ultimi annunci":"Latest listings", "Vedi tutti →":"See all →",
  "La cronologia apparirà dopo il primo controllo di Subot.":"History will appear after Subot's first check.",
  "Titolo":"Title", "Cerca per titolo…":"Search by title…", "Tutti i marketplace":"All marketplaces",
  "Tutti gli esiti":"All outcomes", "In coda e in elaborazione":"Queued and processing", "Solo oggi":"Today only",
  "Precedenti":"Previous", "Pagina":"Page", "Successivi":"Next",
  "In pausa":"Paused", "In attesa":"Waiting", "Controllata":"Checked", "Modifica":"Edit",
  "Pausa":"Pause", "Riattiva":"Resume", "Modifica ricerca":"Edit search", "Nuova ricerca":"New search",
  "Nome":"Name", "URL della ricerca":"Search URL", "Annulla":"Cancel", "Salva":"Save", "+ Nuova ricerca":"+ New search",
  "Predefinito del modello":"Model default", "Nessuno":"None", "Minimo":"Minimal", "Basso":"Low",
  "Medio":"Medium", "Alto":"High", "Molto alto":"Very high", "Massimo":"Max",
  "Tentativi massimi":"Max retries", "Risultati per ricerca web":"Results per web search",
  "Risultati web totali":"Total web results", "Pagine web lette":"Web pages read",
  "Token per pagina letta":"Tokens per page read",
  "La dashboard in esecuzione è una versione precedente. Riavviala per modificare le impostazioni.":"The running dashboard is an older version. Restart it to edit the settings.",
  "Salvato · lascia vuoto per mantenerlo":"Saved · leave empty to keep it", "Non impostato":"Not set",
  "Configurato":"Configured", "Da configurare":"Not configured", "Generali":"General",
  "Filtro AI":"AI filter", "Valuta i nuovi annunci prima di notificarli":"Evaluate new listings before notifying",
  "Notifiche":"Notifications", "Controllo ogni":"Check every", "da":"from", "a":"to",
  "Minimo in secondi":"Minimum in seconds", "Massimo in secondi":"Maximum in seconds", "secondi":"seconds",
  "Configurazione":"Configuration",
  "Token del bot creato con BotFather e chat che riceve gli annunci.":"Token of the bot created with BotFather and the chat that receives the listings.",
  "Token del bot":"Bot token", "Server e topic su cui pubblicare le notifiche.":"Server and topic to publish notifications to.",
  "Token di accesso (facoltativo)":"Access token (optional)", "Rimuovi token":"Remove token",
  "Modello usato per valutare gli annunci secondo le regole.":"Model used to evaluate listings against the rules.",
  "Modello":"Model", "provider/modello":"provider/model", "Ragionamento":"Reasoning",
  "Limiti avanzati":"Advanced limits", "Salva impostazioni":"Save settings",
  "Il filtro AI è spento: le regole verranno usate quando lo attivi in":"The AI filter is off: the rules will be used once you turn it on in",
  "Descrivi cosa deve cercare il filtro AI: gli annunci che non rispettano queste regole vengono scartati senza notifica.":"Describe what the AI filter should look for: listings that don't match these rules are rejected without a notification.",
  "Salvate in prompts/rules.md":"Saved in prompts/rules.md", "Salva regole":"Save rules",
  "Salvato su disco. Le modifiche saranno applicate all’avvio.":"Saved to disk. Changes will apply on start.",
  "Salvato su disco. Riavvia il bot per applicare le modifiche.":"Saved to disk. Restart the bot to apply the changes.",
  "Bot attivo":"Bot running", "Bot fermo":"Bot stopped", "Avvio…":"Starting…", "Arresto…":"Stopping…",
  "Riavvio…":"Restarting…", "Bot attivo · gestione esterna":"Bot running · managed externally",
  "Stato non disponibile":"Status unavailable",
  "Fermare il bot? Gli annunci in coda resteranno salvati.":"Stop the bot? Queued listings will be kept.",
  "Bot avviato.":"Bot started.", "Bot riavviato con le impostazioni salvate.":"Bot restarted with the saved settings.",
  "Bot fermato. La coda è stata conservata.":"Bot stopped. The queue was kept.",
  "Il minimo supera il massimo.":"The minimum is greater than the maximum.",
  // Messages sent by the dashboard server.
  "Credenziale non valida.":"Invalid credential.", "Solo il token ntfy è facoltativo.":"Only the ntfy token is optional.",
  "Valore non valido.":"Invalid value.", "I limiti del filtro AI devono essere numeri interi.":"AI filter limits must be whole numbers.",
  "Livello di ragionamento non valido.":"Invalid reasoning level.",
  "Il server ntfy deve essere un URL http(s) valido.":"The ntfy server must be a valid http(s) URL.",
  "Configurazione cambiata. Ricarica la pagina.":"Configuration changed. Reload the page.",
  "Inserisci almeno una regola.":"Enter at least one rule.", "Ricerca non valida.":"Invalid search.",
  "Ricerca già presente.":"Search already exists.",
  "Verifica le parole chiave e i prezzi della ricerca Wallapop.":"Check the Wallapop search keywords and prices.",
  "I limiti già impostati non possono essere vuoti.":"Previously set limits cannot be blank.",
  "Inserisci un URL HTTPS di ricerca supportato.":"Enter a supported HTTPS search URL.",
  "Subot richiede almeno una ricerca attiva.":"Subot needs at least one active search.",
  "Seleziona almeno un canale con credenziali configurate.":"Select at least one channel with configured credentials.",
  "Limiti del filtro AI non validi: tentativi 0–3, risultati di ricerca 1–25 e totale risultati non inferiore ai risultati per ricerca.":"Invalid AI filter limits: retries 0–3, search results 1–25 and total results no lower than results per search.",
  "Configura OpenRouter e salva le regole prima di attivare il filtro.":"Configure OpenRouter and save the rules before turning on the filter.",
  "Operazione sconosciuta.":"Unknown operation.",
  "Operazione in corso o stato del bot cambiato.":"Operation in progress or bot status changed.",
  "Configurazione non valida. Il bot continua con le impostazioni precedenti.":"Invalid configuration. The bot keeps running with the previous settings.",
  "Il bot non risponde. Controlla lo stato prima di riprovare.":"The bot is not responding. Check its status before retrying.",
  "Avvio non riuscito. Controlla subot.log.":"Start failed. Check subot.log.",
  "Operazione non riuscita. Controlla i log del bot.":"Operation failed. Check the bot logs.",
  "Operazione non confermata. Controlla i log del bot.":"Operation not confirmed. Check the bot logs.",
  "Dati non validi. Verifica i valori e config.json.":"Invalid data. Check the values and config.json.",
  "Controlla i file di Subot e i permessi di accesso.":"Check Subot's files and access permissions."
};
let lang = localStorage.getItem("subot-lang") === "it" ? "it" : "en";
const t = text => lang === "en" ? english[text] ?? text : text;
const locale = () => lang === "en" ? "en-GB" : "it-IT";

const pages = ["Dashboard", "Annunci", "Ricerche", "Regole AI", "Impostazioni"];
const markets = {subito:"Subito", vinted:"Vinted", wallapop:"Wallapop"};
const statuses = {notified:"Notificato", rejected:"Scartato", queued:"In coda",
  claimed:"In elaborazione", failed:"Errore", baseline:"Prima scansione"};
const esc = value => String(value ?? "").replaceAll("&","&amp;").replaceAll("<","&lt;")
  .replaceAll('"',"&quot;").replaceAll(">","&gt;");
const money = value => new Intl.NumberFormat(locale(), {style:"currency", currency:"EUR"}).format(value);
const timestamp = seconds => new Date(seconds*1000).toLocaleString(locale(), {
  day:"2-digit", month:"short", hour:"2-digit", minute:"2-digit"});
const checked = value => value ? "checked" : "";
let config, home, items = [], page = 0, offset = 0, sequence = 0, delay;
let saved = "";

function translatePage() {
  document.documentElement.lang = lang;
  $("#lang").value = lang;
  for (const element of document.querySelectorAll("[data-text]")) element.textContent = t(element.dataset.text);
  for (const element of document.querySelectorAll("[data-label]")) element.ariaLabel = t(element.dataset.label);
}
translatePage();
$("#lang").addEventListener("change", event=>{
  lang = event.target.value;
  localStorage.setItem("subot-lang", lang);
  translatePage();
  renderStatus($("#bot-state").dataset.state || "unknown");
  if (config) show(page);
});

async function api(path, body) {
  const options = {headers:{"X-Subot":"1"}};
  if (body) {
    options.method = "POST";
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify({...body, revision:config?.revision});
  }
  const response = await fetch("/api/"+path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Richiesta non riuscita.");
  return data;
}

// Notices keep the Italian text so they can be shown again after a language change.
function notify(text) {
  $("#notice span").textContent = t(text);
  $("#notice").hidden = !text;
}
$("#notice button").addEventListener("click", ()=>{
  saved = "";
  notify("");
});

function report(error) {
  const message = error.message === "Failed to fetch" ?
    "Dashboard non raggiungibile. Verifica il servizio locale." : error.message;
  const output = dialog.open && $("dialog output");
  if (output) output.textContent = t(message);
  else notify(message);
}

function preview(item) {
  const fallback = `<span class="thumb placeholder" aria-hidden="true">${esc(markets[item.market]?.[0] || "—")}</span>`;
  return item.image ? `<img class="thumb" loading="lazy" referrerpolicy="no-referrer"
    src="${esc(item.image)}" alt=""><span hidden>${fallback}</span>` : fallback;
}
document.addEventListener("error", event => {
  if (event.target instanceof HTMLImageElement) {
    event.target.nextElementSibling.hidden = false;
    event.target.remove();
  }
}, true);

function rows() {
  if (!items.length) return `<p class="empty">${t("Nessun annuncio da mostrare.")}</p>`;
  return items.map((item, index) => {
    const status = item.status;
    const style = status === "notified" ? "good" : status === "failed" ? "wait" : "";
    return `<button class="entry" data-item="${index}">${preview(item)}
      <span class="grow"><b>${esc(item.title)}</b><br><small>${esc([markets[item.market],item.place,
        timestamp(item.created)].filter(Boolean).join(" · "))}</small></span>
      <span class="badge ${style}">${page === 0 && status === "baseline" ? "" : esc(t(statuses[status]))}</span>
      <span class="price">${item.price == null ? "—" : money(item.price)}</span></button>`;
  }).join("");
}

function detail(item) {
  const descriptions = {
    rejected:"Scartato dal filtro AI. Subot registra solo l’esito della valutazione.",
    baseline:"Già presente al primo controllo. Nessuna notifica prevista.",
    notified:"Notifica inviata.", claimed:"Elaborazione in corso.", queued:"In attesa di elaborazione.",
    failed:"Elaborazione non riuscita. Consulta i log del bot."
  };
  dialog.innerHTML = `<h2>${esc(item.title)}</h2>
    ${item.image ? preview(item) : ""}<p>${esc(t(descriptions[item.status]))}</p>
    <small>${timestamp(item.created)} · ${item.attempts} ${t("tentativi")}</small>
    <div class="actions"><button data-close>${t("Chiudi")}</button>
    ${item.url ? `<a class="button primary" href="${esc(item.url)}" target="_blank" rel="noopener noreferrer">${t("Apri su")} ${esc(markets[item.market])} ↗</a>` : ""}</div>`;
  dialog.showModal();
}

function chart() {
  const max = Math.max(4, Math.ceil(Math.max(...home.series)/4)*4);
  const y = n => 148*(1-n/max);
  const points = home.series.map((n,i)=>i*90+","+y(n)).join(" ");
  return `<svg class="graph" viewBox="-54 -12 622 196" role="img"
    aria-label="${t("Annunci negli ultimi sette giorni")}: ${home.series.join(", ")}">
    ${[0,1,2,3,4].map(i=>`<path d="M0 ${i*37}h540" stroke="#c5d3ca" stroke-dasharray="4 4"/>
      <text x="-10" y="${i*37+5}" font-size="13" text-anchor="end" fill="#596c67">${max-i*max/4}</text>`).join("")}
    <polygon fill="#17615a14" points="0,148 ${points} 540,148"/>
    <polyline fill="none" points="${points}" stroke="#17615a" stroke-width="3" stroke-linejoin="round"/>
    ${home.series.map((n,i)=>`<circle cx="${i*90}" cy="${y(n)}" r="5" stroke="#17615a" stroke-width="3" fill="#fffdf7">
      <title>${n} ${t("annunci")}</title></circle><text x="${i*90}" y="176" text-anchor="middle" fill="#596c67" font-size="14">
      ${i===6?t("Oggi"):new Date(home.days[i]+"T12:00").toLocaleDateString(lang,{weekday:"short"})}</text>`).join("")}
    </svg>`;
}

function overview() {
  items = home.items;
  const total = home.total;
  const polls = config.searches.filter(s=>s.active).map(s=>home.polls[s.id]).filter(Boolean);
  const last = Math.max(...polls.map(p=>p.at));
  const failures = polls.filter(p=>p.failed).length;
  const complete = polls.length === config.searches.filter(s=>s.active).length;
  const counts = home.counts;
  const cards = [
    ["", "Annunci totali", total],
    ["notified", "Notificati", counts.notified || 0],
    ["rejected", "Scartati dall’AI", counts.rejected || 0],
    ["pending", "In coda", (counts.queued || 0) + (counts.claimed || 0)]
  ];
  return `<div class="row top"><small>${polls.length ? t("Ultimo controllo")+" "+timestamp(last) : t("Nessun controllo registrato")}</small>
    <span class="badge ${failures || !complete ? "wait":"good"}"><i class="dot"></i>
    ${failures ? t("Ricerche con errori")+": "+failures : complete ? t("Ultimi controlli riusciti") : t("Controlli da completare")}</span></div>
    <div class="cards">${cards.map(([key,label,count])=>
      `<button data-status="${key}">${t(label)}<b>${count}</b></button>`).join("")}</div>
    ${counts.failed ? `<section><button class="link wait" data-status="failed">${t("Errori")} · ${counts.failed}</button></section>` : ""}
    <div class="charts"><section><div class="row"><h2>${t("Annunci trovati")}</h2><small>${t("Ultimi 7 giorni")}</small></div>${chart()}</section>
    <section><div class="row"><h2>${t("Marketplace")}</h2><small>${t("Intero archivio")}</small></div>
    ${Object.entries(markets).map(([key,label],i)=>{
      const n = home.markets[key], pct = total ? Math.round(n*100/total) : 0;
      return `<div class="market"><div class="row"><span>${label}</span><b>${n} <small> · ${pct}%</small></b></div>
        <div class="track"><div style="width:${pct}%;background:${["#17615a","#598780","#95b9ac"][i]}"></div></div></div>`;
    }).join("")}</section></div>
    <section><div class="row"><h2>${t("Ultimi annunci")}</h2><button class="link" data-page="1">${t("Vedi tutti →")}</button></div>
      <div class="list">${items.length ? rows() : `<p class="empty">${t("La cronologia apparirà dopo il primo controllo di Subot.")}</p>`}</div></section>`;
}

function select(name, label, options, value) {
  return `<select name="${name}" aria-label="${t(label)}"><option value="">${t(label)}</option>
    ${Object.entries(options).map(([k,v])=>`<option value="${k}" ${k===value?"selected":""}>${t(v)}</option>`).join("")}</select>`;
}

function listings(status) {
  offset = 0;
  return `<section><form class="filters"><input name="q" aria-label="${t("Titolo")}" placeholder="${t("Cerca per titolo…")}">
    ${select("market","Tutti i marketplace",markets)}${select("status","Tutti gli esiti",{pending:"In coda e in elaborazione",...statuses},status)}
    <label><input type="checkbox" name="today"> ${t("Solo oggi")}</label></form>
    <div id="results" aria-live="polite"></div></section>`;
}

async function filter() {
  const request = ++sequence;
  const params = new URLSearchParams(new FormData($(".filters")));
  params.set("offset",offset);
  const data = await api("listings?"+params);
  if (request !== sequence) return;
  items = data.items;
  $("#results").innerHTML = rows()+`<div class="row pager"><button data-offset="${offset-data.size}" ${offset?"":"disabled"}>${t("Precedenti")}</button>
    <small>${t("Pagina")} ${offset/data.size+1}</small><button data-offset="${offset+data.size}" ${data.more?"":"disabled"}>${t("Successivi")}</button></div>`;
}

function searches() {
  return `<section>
    ${config.searches.map((s,i)=>{
      const poll = home.polls[s.id];
      const info = !s.active ? t("In pausa") : !poll ? t("In attesa") : t(poll.failed?"Errore":"Controllata")+" · "+timestamp(poll.at);
      return `<div class="row search"><div class="grow"><b>${esc(s.name || new URL(s.url).hostname)}</b> · <small>${info}</small>
        <br><small>${esc(s.url)}</small></div><button class="secondary" data-edit="${i}">${t("Modifica")}</button>
        <button data-toggle="${i}">${t(s.active?"Pausa":"Riattiva")}</button></div>`;
    }).join("")}</section>`;
}

function edit(index) {
  const s = config.searches[index];
  dialog.innerHTML = `<form id="edit" data-index="${index}"><h2>${t(s?"Modifica ricerca":"Nuova ricerca")}</h2>
    <label>${t("Nome")}<input maxlength="80" name="name" value="${esc(s?.name)}"></label>
    <label>${t("URL della ricerca")}<input required type="url" name="url" value="${esc(s?.url)}" placeholder="https://…"></label>
    <output role="alert"></output><div class="row"><button type="button" data-close>${t("Annulla")}</button>
    <button class="primary">${t("Salva")}</button></div></form>`;
  dialog.showModal();
}

const efforts = {"":"Predefinito del modello", none:"Nessuno", minimal:"Minimo", low:"Basso",
  medium:"Medio", high:"Alto", xhigh:"Molto alto", max:"Massimo"};
const limits = [
  ["llm_max_retries","Tentativi massimi",0,3],
  ["llm_web_search_max_results","Risultati per ricerca web",1,25],
  ["llm_web_search_max_total_results","Risultati web totali",1],
  ["llm_web_fetch_max_uses","Pagine web lette",1],
  ["llm_web_fetch_max_content_tokens","Token per pagina letta",1]
];

let openSections = new Set();
document.addEventListener("toggle", event=>{
  const key = event.target.dataset?.section;
  if (key) event.target.open ? openSections.add(key) : openSections.delete(key);
}, true);
// A closed section would hide the field the browser wants to flag as invalid.
document.addEventListener("invalid", event=>{
  const section = event.target.closest("details");
  if (section) section.open = true;
}, true);

function preferences() {
  if (!config.options || !config.stored) {
    return `<p class="empty">${t("La dashboard in esecuzione è una versione precedente. Riavviala per modificare le impostazioni.")}</p>`;
  }
  const o = config.options, stored = config.stored;
  const check = (name,label,value)=>`<label><input type="checkbox" name="${name}" ${checked(value)}> ${t(label)}</label>`;
  const text = (name,label,extra="")=>`<label class="grow">${t(label)}
    <input name="opt:${name}" value="${esc(o[name])}" ${extra}></label>`;
  const secret = (name,label)=>`<label class="grow">${t(label)}
    <input type="password" autocomplete="off" name="secret:${name}"
      placeholder="${t(stored[name] ? "Salvato · lascia vuoto per mantenerlo" : "Non impostato")}"></label>`;
  const section = (key,title,ready,hint,body)=>`<details data-section="${key}" ${openSections.has(key)?"open":""}>
    <summary><b>${title}</b><span class="badge ${ready?"good":"wait"}">${t(ready?"Configurato":"Da configurare")}</span></summary>
    <small>${t(hint)}</small>${body}</details>`;
  const ready = {
    telegram: stored.telegram_bot_token && o.telegram_chat_id,
    ntfy: o.ntfy_server && stored.ntfy_topic,
    ai: stored.openrouter_api_key && o.openrouter_model
  };
  return `<section class="settings"><form id="settings">
    <div class="group"><h2>${t("Generali")}</h2>
      <div class="field"><span>${t("Filtro AI")}</span>${check("ai","Valuta i nuovi annunci prima di notificarli",config.ai)}</div>
      <div class="field"><span>${t("Notifiche")}</span><div class="inline">
        ${check("telegram","Telegram",config.channels.includes("telegram"))}${check("ntfy","ntfy",config.channels.includes("ntfy"))}</div></div>
      <div class="field"><span>${t("Controllo ogni")}</span><div class="inline">
        ${["minimum","maximum"].map((key,i)=>`<label>${t(i?"a":"da")}
          <input type="number" min="1" required name="${key}" value="${config[key]}" aria-label="${t(i?"Massimo in secondi":"Minimo in secondi")}"></label>`).join("")}
        <small>${t("secondi")}</small></div></div>
    </div>
    <h2 class="sub">${t("Configurazione")}</h2>
    ${section("telegram","Telegram",ready.telegram,"Token del bot creato con BotFather e chat che riceve gli annunci.",
      `<div class="row">${secret("telegram_bot_token","Token del bot")}${text("telegram_chat_id","Chat ID")}</div>`)}
    ${section("ntfy","ntfy",ready.ntfy,"Server e topic su cui pubblicare le notifiche.",
      `<div class="row">${text("ntfy_server","Server",'type="url" placeholder="https://ntfy.sh"')}${secret("ntfy_topic","Topic")}</div>
      <div class="row">${secret("ntfy_token","Token di accesso (facoltativo)")}
      ${stored.ntfy_token ? check("clear:ntfy_token","Rimuovi token",false) : ""}</div>`)}
    ${section("ai",t("Filtro AI")+" · OpenRouter",ready.ai,"Modello usato per valutare gli annunci secondo le regole.",
      `<div class="row">${secret("openrouter_api_key","API key")}
      ${text("openrouter_model","Modello",`placeholder="${t("provider/modello")}"`)}</div>
      <label>${t("Ragionamento")}<select name="opt:llm_reasoning_effort">${Object.entries(efforts).map(([k,v])=>
        `<option value="${k}" ${k===(o.llm_reasoning_effort ?? "")?"selected":""}>${t(v)}</option>`).join("")}</select></label>
      <details data-section="limits" ${openSections.has("limits")?"open":""}><summary>${t("Limiti avanzati")}</summary>
      <div class="limits">${limits.map(([name,label,min,max])=>`<label>${t(label)}
        <input type="number" name="opt:${name}" ${o[name] != null ? "required" : ""}
          min="${min}" ${max?`max="${max}"`:""} value="${o[name] ?? ""}"></label>`).join("")}</div></details>`)}
    <div class="save"><button class="primary">${t("Salva impostazioni")}</button></div></form>
    </section>`;
}

function aiRules() {
  const off = config.ai ? "" : `<p class="note">${t("Il filtro AI è spento: le regole verranno usate quando lo attivi in")}
    <button class="link" data-page="4">${t("Impostazioni")}</button>.</p>`;
  return `<section class="rules"><p>${t("Descrivi cosa deve cercare il filtro AI: gli annunci che non rispettano queste regole vengono scartati senza notifica.")}</p>${off}
    <form id="rules"><textarea required rows="18" name="rules" aria-label="${t("Regole AI")}">${esc(config.rules)}</textarea>
    <div class="row"><small>${t("Salvate in prompts/rules.md")}</small><button class="primary">${t("Salva regole")}</button></div></form></section>`;
}

function show(index,status) {
  clearTimeout(delay);
  sequence++;
  dialog.close();
  page = index;
  notify(saved);
  $("nav").innerHTML = pages.map((p,i)=>`<button data-page="${i}" ${i===page?'class="active" aria-current="page"':""}>${t(p)}</button>`).join("");
  main.innerHTML = (page ? `<div class="row top"><h1>${t(pages[page])}</h1>${page===2 ? `<button class="primary" data-edit="${config.searches.length}">${t("+ Nuova ricerca")}</button>` : ""}</div>` : "") +
    [overview,listings,searches,aiRules,preferences][page](status);
  if (page===1) filter().catch(report);
  window.scrollTo(0,0);
}

async function save(body) {
  config = await api("settings",body);
  saved = $("#bot-state").dataset.state === "stopped"
    ? "Salvato su disco. Le modifiche saranno applicate all’avvio."
    : "Salvato su disco. Riavvia il bot per applicare le modifiche.";
  dialog.close();
  if (page>=2) show(page);
  notify(saved);
}

const botStates = {
  running:"Bot attivo", stopped:"Bot fermo", starting:"Avvio…", stopping:"Arresto…",
  restarting:"Riavvio…", unmanaged:"Bot attivo · gestione esterna", unknown:"Stato non disponibile"
};
let controlling = false, statusRequest = 0;

function renderStatus(state) {
  const label = $("#bot-state");
  label.dataset.state = state;
  label.textContent = t(botStates[state] || botStates.unknown);
  $("#start").hidden = state !== "stopped";
  $("#restart").hidden = $("#stop").hidden = state !== "running";
}

async function checkStatus() {
  if (controlling || document.hidden) return;
  const request = ++statusRequest;
  const data = await api("status").catch(()=>({status:"unknown"}));
  if (request === statusRequest) renderStatus(data.status);
}

$("#controls").addEventListener("click", async event=>{
  const action = event.target.closest("button")?.id;
  if (!action || controlling) return;
  if (action === "stop" && !confirm(t("Fermare il bot? Gli annunci in coda resteranno salvati."))) return;
  controlling = true;
  statusRequest++;
  renderStatus({start:"starting",restart:"restarting",stop:"stopping"}[action]);
  const revision = config?.revision;
  saved = "";
  notify("");
  try {
    await api(action,{});
    if (revision === config?.revision) {
      saved = {start:"Bot avviato.",restart:"Bot riavviato con le impostazioni salvate.",
               stop:"Bot fermato. La coda è stata conservata."}[action];
    }
    notify(saved);
    await refresh();
  } catch (error) {
    saved = error.message;
    report(error);
  } finally {
    controlling = false;
    checkStatus();
  }
});
checkStatus();
setInterval(checkStatus, 3000);
document.addEventListener("visibilitychange",checkStatus);

document.addEventListener("click", event=>{
  const button = event.target.closest("button");
  if (!button || !config) return;
  const d = button.dataset;
  if ("page" in d) show(+d.page);
  if ("status" in d) show(1,d.status);
  if ("item" in d) detail(items[d.item]);
  if ("close" in d) dialog.close();
  if ("edit" in d) edit(+d.edit);
  if ("toggle" in d) {
    const searches = structuredClone(config.searches);
    searches[d.toggle].active = !searches[d.toggle].active;
    save({kind:"searches",searches}).catch(report);
  }
  if ("offset" in d) {
    offset = +d.offset;
    filter().catch(report);
    window.scrollTo(0,0);
  }
});
main.addEventListener("input", event=>{
  if (!event.target.closest(".filters")) return;
  offset=0;
  clearTimeout(delay);
  sequence++;
  delay=setTimeout(()=>filter().catch(report),200);
});
document.addEventListener("submit", event=>{
  event.preventDefault();
  const form = event.target, fields = new FormData(form);
  if (form.id==="edit") {
    const searches = structuredClone(config.searches), i = +form.dataset.index;
    searches[i] = {name:fields.get("name"),url:fields.get("url").trim(),active:searches[i]?.active ?? true};
    save({kind:"searches", searches}).catch(report);
  } else if (form.id==="rules") {
    save({kind:"rules",rules:fields.get("rules")}).catch(report);
  } else if (form.id==="settings") {
    if (+fields.get("minimum")>+fields.get("maximum")) return report(new Error("Il minimo supera il massimo."));
    const channels = [...new Set([...config.channels,"telegram","ntfy"])].filter(c=>fields.has(c));
    const options = {}, secrets = {};
    for (const name of Object.keys(config.options)) {
      const value = fields.get("opt:"+name).trim();
      options[name] = name === "llm_reasoning_effort" ? value || null
        : typeof config.options[name] === "string" ? value : value === "" ? null : +value;
    }
    for (const name of Object.keys(config.stored)) secrets[name] = fields.get("secret:"+name);
    const clear = fields.has("clear:ntfy_token") ? ["ntfy_token"] : [];
    save({kind:"settings",ai:fields.has("ai"),channels,options,secrets,clear,
      minimum:+fields.get("minimum"),maximum:+fields.get("maximum")}).catch(report);
  }
});

async function refresh() {
  if (page!==0 || dialog.open || document.hidden) return;
  const request = ++sequence;
  const data = await Promise.all([api("settings"),api("home")]);
  if (sequence!==request || dialog.open) return;
  [config,home]=data;
  if (!$("nav button")) show(0);
  else {
    notify(saved);
    main.innerHTML=overview();
  }
}
refresh().catch(report);
setInterval(()=>refresh().catch(report),30000);
document.addEventListener("visibilitychange",()=>refresh().catch(report));
