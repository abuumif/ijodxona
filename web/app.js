const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
if (tg) { tg.ready(); tg.expand(); }
const tgUser = tg && tg.initDataUnsafe && tg.initDataUnsafe.user ? tg.initDataUnsafe.user : null;
const USER_KEY = tgUser ? `tg_${tgUser.id}` : (localStorage.getItem("ijod_ukey") || (() => {
  const k = "u_" + Math.random().toString(36).slice(2, 10);
  localStorage.setItem("ijod_ukey", k);
  return k;
})());

let META = { donate_card: "", donate_holder: "", donate_note: "", admin_id: 0 };
let authorFilter = null;

function toast(m) {
  const el = document.getElementById("toast");
  el.textContent = m; el.classList.add("show");
  setTimeout(() => el.classList.remove("show"), 2000);
}
function esc(s) {
  return String(s || "").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");
}
function toggleSearch() {
  document.getElementById("searchDrawer").classList.toggle("hidden");
}
function switchTab(name) {
  document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
  document.querySelectorAll(".dock-btn").forEach(b => b.classList.remove("active"));
  document.getElementById(`tab-${name}`).classList.add("active");
  document.querySelector(`.dock-btn[data-tab="${name}"]`)?.classList.add("active");
  if (name === "home") { loadAds(); loadWorks(); }
  if (name === "authors") loadAuthors();
  if (name === "saved") loadSaved();
  if (name === "admin") loadAdminAds();
}

async function loadMeta() {
  META = await (await fetch("/api/meta")).json();
  document.getElementById("dCard").textContent = META.donate_card;
  document.getElementById("dHolder").textContent = META.donate_holder;
  document.getElementById("dNote").textContent = META.donate_note;
  document.getElementById("aCard").value = META.donate_card || "";
  document.getElementById("aHolder").value = META.donate_holder || "";
  document.getElementById("aNote").value = META.donate_note || "";
  if (tgUser && tgUser.first_name) {
    document.getElementById("wAuthor").value = [tgUser.first_name, tgUser.last_name].filter(Boolean).join(" ");
  }
}

async function loadAds() {
  const ads = await (await fetch("/api/ads")).json();
  document.getElementById("adsBox").innerHTML = ads.map(a => `
    <div class="ad"><h4>${esc(a.title)}</h4><div>${esc(a.text)}</div>
    ${a.link ? `<a href="${esc(a.link)}" target="_blank">Havola →</a>` : ""}</div>
  `).join("");
}

function renderCards(works, targetId) {
  const box = document.getElementById(targetId);
  if (!works.length) { box.innerHTML = `<div class="panel">Asarlar topilmadi.</div>`; return; }
  box.innerHTML = works.map(w => `
    <div class="work-card" onclick="openWork(${w.id})">
      <div class="meta"><span class="tag">${w.category === "sher" ? "She’r" : "Hikoya"}</span><span>${esc(w.created_at)}</span></div>
      <h3>${esc(w.title)}</h3>
      <p class="excerpt">${esc(w.content.slice(0, 175))}${w.content.length > 175 ? "..." : ""}</p>
      <div class="meta"><span>✍ ${esc(w.author_name)}</span><span>👁 ${w.views} • ❤️ ${w.likes} • 💬 ${w.comments_count}</span></div>
    </div>
  `).join("");
}

async function loadWorks() {
  const q = new URLSearchParams();
  const cat = document.getElementById("qCat").value;
  const sort = document.getElementById("qSort").value;
  const search = document.getElementById("qSearch").value.trim();
  if (cat) q.set("category", cat);
  if (sort) q.set("sort", sort);
  if (search) q.set("search", search);
  if (authorFilter) q.set("author_id", authorFilter.id);

  const chip = document.getElementById("filterChip");
  if (authorFilter) {
    chip.classList.remove("hidden");
    chip.innerHTML = `✍ ${esc(authorFilter.name)} <button onclick="clearFilter()">✕</button>`;
  } else chip.classList.add("hidden");

  const works = await (await fetch(`/api/works?${q}`)).json();
  renderCards(works, "worksBox");
}

function clearFilter() { authorFilter = null; loadWorks(); }

async function loadSaved() {
  const works = await (await fetch(`/api/works?saved_by=${encodeURIComponent(USER_KEY)}`)).json();
  renderCards(works, "savedBox");
}

async function openWork(id) {
  const w = await (await fetch(`/api/works/${id}?user_key=${encodeURIComponent(USER_KEY)}`)).json();
  document.getElementById("workDetail").innerHTML = `
    <div class="meta"><span class="tag">${w.category === "sher" ? "She’r" : "Hikoya"}</span><span>${esc(w.created_at)}</span></div>
    <h2 style="font-family:'Newsreader',serif;font-size:32px;margin:4px 0;">${esc(w.title)}</h2>
    <div class="muted">✍ ${esc(w.author_name)} • 👁 ${w.views}</div>
    <div class="full-text" id="fullText">${esc(w.content)}</div>
    <div class="actions">
      <button class="btn-sec" id="likeBtn" onclick="toggleLike(${w.id})">${w.liked ? "❤️" : "🤍"} (${w.likes})</button>
      <button class="btn-sec" id="saveBtn" onclick="toggleSave(${w.id})">${w.saved ? "🔖 Saqlangan" : "📑 Saqlash"}</button>
      <button class="btn-sec" onclick="copyFull()">📋 Nusxa</button>
      <button class="btn-sec" onclick="filterAuthor(${w.author_id}, '${esc(w.author_name).replaceAll("'","\\'")}')">📚 Muallif asarlari</button>
    </div>
    <hr/>
    <h3>Izohlar (${w.comments.length})</h3>
    <input id="cName" type="text" placeholder="Ismingiz" value="${tgUser ? esc(tgUser.first_name) : ""}" />
    <textarea id="cText" rows="2" placeholder="Izoh yozing..."></textarea>
    <button class="btn-primary" onclick="sendComment(${w.id})">Izoh qoldirish</button>
    <div style="margin-top:10px;">
      ${w.comments.map(c => `<div class="comment"><b>${esc(c.author_name)}</b> <span class="muted">• ${esc(c.created_at)}</span><div>${esc(c.text)}</div></div>`).join("")}
    </div>
  `;
  document.getElementById("workModal").classList.remove("hidden");
  loadWorks();
}

async function toggleLike(id) {
  const r = await (await fetch(`/api/works/${id}/like`, {
    method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({user_key: USER_KEY})
  })).json();
  document.getElementById("likeBtn").textContent = `${r.liked ? "❤️" : "🤍"} (${r.likes})`;
  loadWorks();
}

async function toggleSave(id) {
  const r = await (await fetch(`/api/works/${id}/bookmark`, {
    method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({user_key: USER_KEY})
  })).json();
  document.getElementById("saveBtn").textContent = r.saved ? "🔖 Saqlangan" : "📑 Saqlash";
  toast(r.saved ? "Saqlandi" : "Olib tashlandi");
}

async function copyFull() {
  await navigator.clipboard.writeText(document.getElementById("fullText").innerText);
  toast("Nusxa olindi!");
}

async function sendComment(id) {
  const author_name = document.getElementById("cName").value.trim() || "Mehmon";
  const text = document.getElementById("cText").value.trim();
  if (!text) return toast("Izoh yozing");
  await fetch(`/api/works/${id}/comments`, {
    method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({author_name, text})
  });
  toast("Izoh qo‘shildi");
  openWork(id);
}

async function submitWork() {
  const payload = {
    author_name: document.getElementById("wAuthor").value.trim(),
    category: document.getElementById("wCat").value,
    title: document.getElementById("wTitle").value.trim(),
    content: document.getElementById("wContent").value.trim(),
    tg_id: tgUser ? tgUser.id : null
  };
  const res = await fetch("/api/works", {
    method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(payload)
  });
  if (!res.ok) return toast("Maydonlarni to‘ldiring");
  document.getElementById("wTitle").value = "";
  document.getElementById("wContent").value = "";
  toast("Chop etildi!");
  switchTab("home");
}

async function loadAuthors() {
  const authors = await (await fetch("/api/authors")).json();
  document.getElementById("authorsBox").innerHTML = authors.map(a => `
    <div class="author-card" onclick="filterAuthor(${a.id}, '${esc(a.name).replaceAll("'","\\'")}')">
      <h3 style="margin:0 0 4px;">✍ ${esc(a.name)}</h3>
      <div class="muted">📚 ${a.works_count} ta asar • ❤️ ${a.total_likes} • 👁 ${a.total_views}</div>
    </div>
  `).join("");
}

function filterAuthor(id, name) {
  closeModal("workModal");
  authorFilter = { id, name };
  switchTab("home");
}

function openDonate() { document.getElementById("donateModal").classList.remove("hidden"); }
function closeModal(id) { document.getElementById(id).classList.add("hidden"); }
function bgClose(e, id) { if (e.target.id === id) closeModal(id); }
async function copyCard() { await navigator.clipboard.writeText(META.donate_card || ""); toast("Karta nusxalandi!"); }

async function saveDonate() {
  const admin_id = tgUser ? tgUser.id : (META.admin_id || 0);
  const res = await fetch("/api/admin/donate", {
    method: "POST", headers: {"Content-Type":"application/json"},
    body: JSON.stringify({
      admin_id,
      card_number: document.getElementById("aCard").value.trim(),
      holder: document.getElementById("aHolder").value.trim(),
      note: document.getElementById("aNote").value.trim()
    })
  });
  toast(res.ok ? "Saqlandi!" : "Ruxsat yo‘q");
  loadMeta();
}

async function addAd() {
  const admin_id = tgUser ? tgUser.id : (META.admin_id || 0);
  const res = await fetch("/api/admin/ads", {
    method: "POST", headers: {"Content-Type":"application/json"},
    body: JSON.stringify({
      admin_id,
      title: document.getElementById("adTitle").value.trim(),
      text: document.getElementById("adText").value.trim(),
      link: document.getElementById("adLink").value.trim()
    })
  });
  if (res.ok) {
    document.getElementById("adTitle").value = "";
    document.getElementById("adText").value = "";
    document.getElementById("adLink").value = "";
    toast("Qo‘shildi!");
    loadAdminAds(); loadAds();
  } else toast("Ruxsat yo‘q");
}

async function loadAdminAds() {
  const ads = await (await fetch("/api/ads")).json();
  document.getElementById("adminAdsBox").innerHTML = ads.map(a => `
    <div class="ad"><b>${esc(a.title)}</b> — ${esc(a.text)}
    <div><button class="btn-sec" style="margin-top:6px;" onclick="delAd(${a.id})">O‘chirish</button></div></div>
  `).join("");
}

async function delAd(id) {
  const admin_id = tgUser ? tgUser.id : (META.admin_id || 0);
  await fetch(`/api/admin/ads/${id}?admin_id=${admin_id}`, { method: "DELETE" });
  toast("O‘chirildi");
  loadAdminAds(); loadAds();
}

loadMeta(); loadAds(); loadWorks();
