const STORAGE_KEY = "ijodxona_data_v1";

const DEFAULT_DATA = {
  donate: {
    card: "8600 0000 0000 0000",
    holder: "Ijodxona loyihasi",
    note: "Loyiha rivoji uchun o‘z hissangizni qo‘shing"
  },
  ads: [
    {
      id: 1,
      title: "Ijodxona taklifi",
      text: "O‘z she’r yoki hikoyangizni yuklang va boshqa ijodkorlar bilan fikr almashing!",
      link: ""
    }
  ],
  works: [
    {
      id: 1,
      author: "Sardor Aliyev",
      title: "Eski daftardagi kuz",
      category: "sher",
      content: "Sarg‘aygan varoqlar shivirlar asta,\nQalamim uchida qoldi bir nafas.\nKuz keldi, xotira bo‘ldi bir dasta,\nYurakda jimlikdan o‘zga sado yo‘q...\n\nYomg‘irlar yuvadi ko‘cha changini,\nAmmo o‘chirmaydi dilning rangini.",
      views: 142,
      likes: 38,
      likedByMe: false,
      createdAt: "2026-12-20 18:30",
      comments: [
        { author: "Malika", text: "Juda ta'sirli misralar bo'libdi!", createdAt: "2026-12-21 10:12" }
      ]
    },
    {
      id: 2,
      author: "Dilnoza Karimova",
      title: "Chiroq tagidagi xat",
      category: "hikoya",
      content: "Kechki soat o‘n birlarda qari soatning chiqillashi xonani butunlay qoplab oldi. Stol ustidagi sariq chiroq ostida uch yil oldin yozilib, lekin hech qachon jo‘natilmagan xat yotardi.\n\nU xatni ochmadi. Shunchaki ustiga yana bir qator yozib qo‘ydi: «Ba’zi so‘zlar aytilmagani uchun ham abadiy yashaydi.»",
      views: 97,
      likes: 24,
      likedByMe: false,
      createdAt: "2026-12-21 21:05",
      comments: []
    },
    {
      id: 3,
      author: "Sardor Aliyev",
      title: "Shahar chiroqlari",
      category: "sher",
      content: "Osmonning etagida yulduzlar so‘nar,\nPastda esa uyg‘onar minglab deraza.\nHar bir uy ichida bir qissa yashar,\nHar bir yurak — o‘ziga yarasha jazo.",
      views: 64,
      likes: 19,
      likedByMe: false,
      createdAt: "2026-12-22 14:40",
      comments: []
    }
  ]
};

function loadData() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return structuredClone(DEFAULT_DATA);
    return JSON.parse(raw);
  } catch {
    return structuredClone(DEFAULT_DATA);
  }
}

function saveData() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(STATE));
}

let STATE = loadData();
let selectedAuthor = null;

function toast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.add("show");
  setTimeout(() => el.classList.remove("show"), 2000);
}

function escapeHtml(str) {
  return String(str || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function nowStr() {
  const d = new Date();
  const pad = n => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function switchTab(name) {
  document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
  document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
  document.getElementById(`tab-${name}`).classList.add("active");
  document.querySelector(`.tab[data-tab="${name}"]`)?.classList.add("active");
  if (name === "home") { renderAds(); renderWorks(); }
  if (name === "authors") renderAuthors();
  if (name === "admin") renderAdmin();
}

function renderAds() {
  const box = document.getElementById("adsBanner");
  box.innerHTML = STATE.ads.map(ad => `
    <div class="ad-card">
      <h4>${escapeHtml(ad.title)}</h4>
      <p>${escapeHtml(ad.text)}</p>
      ${ad.link ? `<a href="${escapeHtml(ad.link)}" target="_blank" rel="noopener">Batafsil →</a>` : ""}
    </div>
  `).join("");
}

function renderWorks() {
  const cat = document.getElementById("categoryFilter").value;
  const sort = document.getElementById("sortFilter").value;
  const search = document.getElementById("searchInput").value.trim().toLowerCase();

  const badge = document.getElementById("authorFilterBadge");
  if (selectedAuthor) {
    badge.classList.remove("hidden");
    badge.innerHTML = `✍ Muallif: <b>${escapeHtml(selectedAuthor)}</b> <button onclick="clearAuthorFilter()">✕</button>`;
  } else {
    badge.classList.add("hidden");
  }

  let list = STATE.works.filter(w => {
    if (cat && w.category !== cat) return false;
    if (selectedAuthor && w.author.toLowerCase() !== selectedAuthor.toLowerCase()) return false;
    if (search) {
      const hay = `${w.title} ${w.content} ${w.author}`.toLowerCase();
      if (!hay.includes(search)) return false;
    }
    return true;
  });

  if (sort === "popular") list.sort((a, b) => (b.likes * 3 + b.views) - (a.likes * 3 + a.views));
  else if (sort === "likes") list.sort((a, b) => b.likes - a.likes);
  else if (sort === "views") list.sort((a, b) => b.views - a.views);
  else list.sort((a, b) => b.id - a.id);

  const box = document.getElementById("worksList");
  if (!list.length) {
    box.innerHTML = `<div class="notebook-card">Hozircha asarlar topilmadi.</div>`;
    return;
  }

  box.innerHTML = list.map(w => `
    <div class="work-card" onclick="openWork(${w.id})">
      <div class="work-meta">
        <span class="badge">${w.category === "sher" ? "She'r" : "Hikoya"}</span>
        <span>${escapeHtml(w.createdAt)}</span>
      </div>
      <h3>${escapeHtml(w.title)}</h3>
      <p class="work-excerpt">${escapeHtml(w.content.slice(0, 170))}${w.content.length > 170 ? "..." : ""}</p>
      <div class="work-footer">
        <span>✍ ${escapeHtml(w.author)}</span>
        <span>👁 ${w.views} &nbsp; ❤️ ${w.likes} &nbsp; 💬 ${w.comments.length}</span>
      </div>
    </div>
  `).join("");
}

function clearAuthorFilter() {
  selectedAuthor = null;
  renderWorks();
}

function openWork(id) {
  const w = STATE.works.find(x => x.id === id);
  if (!w) return;
  w.views += 1;
  saveData();

  document.getElementById("workDetail").innerHTML = `
    <div class="work-meta">
      <span class="badge">${w.category === "sher" ? "She'r" : "Hikoya"}</span>
      <span>${escapeHtml(w.createdAt)}</span>
    </div>
    <h2 style="font-family:'Cormorant Garamond',serif;font-size:30px;margin:4px 0;">${escapeHtml(w.title)}</h2>
    <div class="muted">✍ Muallif: <b>${escapeHtml(w.author)}</b> • 👁 ${w.views} ko‘rish</div>
    <div class="full-content" id="fullTextContent">${escapeHtml(w.content)}</div>
    <div class="action-bar">
      <button class="btn-secondary" id="likeBtn" onclick="toggleLike(${w.id})">${w.likedByMe ? "❤️ Yoqdi" : "🤍 Like"} (${w.likes})</button>
      <button class="btn-secondary" onclick="copyText()">📋 Nusxa olish</button>
      <button class="btn-secondary" onclick="filterByAuthor('${escapeHtml(w.author).replaceAll("'", "\\'")}')">📚 Muallif asarlari</button>
    </div>
    <hr class="divider"/>
    <h3>Izohlar (${w.comments.length})</h3>
    <input id="cName" type="text" placeholder="Ismingiz" />
    <textarea id="cText" rows="2" placeholder="Fikringizni yozing..."></textarea>
    <button class="btn-primary" onclick="submitComment(${w.id})">Izoh qoldirish</button>
    <div style="margin-top:12px;">
      ${w.comments.map(c => `
        <div class="comment-item">
          <b>${escapeHtml(c.author)}</b> <span class="muted">• ${escapeHtml(c.createdAt)}</span>
          <div>${escapeHtml(c.text)}</div>
        </div>
      `).join("")}
    </div>
  `;
  document.getElementById("workModal").classList.remove("hidden");
  renderWorks();
}

function toggleLike(id) {
  const w = STATE.works.find(x => x.id === id);
  if (!w) return;
  w.likedByMe = !w.likedByMe;
  w.likes = Math.max(0, w.likes + (w.likedByMe ? 1 : -1));
  saveData();
  document.getElementById("likeBtn").textContent = `${w.likedByMe ? "❤️ Yoqdi" : "🤍 Like"} (${w.likes})`;
  renderWorks();
}

async function copyText() {
  const txt = document.getElementById("fullTextContent").innerText;
  await navigator.clipboard.writeText(txt);
  toast("Matndan nusxa olindi!");
}

function submitComment(id) {
  const w = STATE.works.find(x => x.id === id);
  if (!w) return;
  const author = document.getElementById("cName").value.trim() || "Mehmon";
  const text = document.getElementById("cText").value.trim();
  if (!text) return toast("Izoh matnini yozing");
  w.comments.unshift({ author, text, createdAt: nowStr() });
  saveData();
  toast("Izoh qo'shildi!");
  openWork(id);
}

function submitWork() {
  const author = document.getElementById("wAuthor").value.trim();
  const category = document.getElementById("wCategory").value;
  const title = document.getElementById("wTitle").value.trim();
  const content = document.getElementById("wContent").value.trim();
  if (!author || !title || !content) return toast("Barcha maydonlarni to'ldiring!");

  const nextId = STATE.works.length ? Math.max(...STATE.works.map(w => w.id)) + 1 : 1;
  STATE.works.unshift({
    id: nextId,
    author,
    title,
    category,
    content,
    views: 0,
    likes: 0,
    likedByMe: false,
    createdAt: nowStr(),
    comments: []
  });
  saveData();
  document.getElementById("wTitle").value = "";
  document.getElementById("wContent").value = "";
  toast("Asaringiz yuklandi!");
  switchTab("home");
}

function renderAuthors() {
  const map = new Map();
  STATE.works.forEach(w => {
    const key = w.author.trim();
    if (!map.has(key)) map.set(key, { name: key, count: 0, likes: 0, views: 0 });
    const a = map.get(key);
    a.count += 1;
    a.likes += w.likes;
    a.views += w.views;
  });
  const authors = Array.from(map.values()).sort((a, b) => b.likes - a.likes);
  document.getElementById("authorsList").innerHTML = authors.map(a => `
    <div class="author-card" onclick="filterByAuthor('${escapeHtml(a.name).replaceAll("'", "\\'")}')">
      <h3 style="margin:0 0 4px;font-family:'Cormorant Garamond',serif;font-size:24px;">✍ ${escapeHtml(a.name)}</h3>
      <div class="muted">📚 ${a.count} ta asar • ❤️ ${a.likes} like • 👁 ${a.views} ko‘rish</div>
    </div>
  `).join("");
}

function filterByAuthor(name) {
  closeModal("workModal");
  selectedAuthor = name;
  switchTab("home");
}

function openDonateModal() {
  document.getElementById("donateCard").textContent = STATE.donate.card;
  document.getElementById("donateHolder").textContent = STATE.donate.holder;
  document.getElementById("donateNote").textContent = STATE.donate.note;
  document.getElementById("donateModal").classList.remove("hidden");
}

function closeModal(id) {
  document.getElementById(id).classList.add("hidden");
}

function backdropClose(e, id) {
  if (e.target.id === id) closeModal(id);
}

async function copyDonateCard() {
  await navigator.clipboard.writeText(STATE.donate.card || "");
  toast("Karta raqamidan nusxa olindi!");
}

function renderAdmin() {
  document.getElementById("aCard").value = STATE.donate.card;
  document.getElementById("aHolder").value = STATE.donate.holder;
  document.getElementById("aNote").value = STATE.donate.note;
  document.getElementById("adminAdsList").innerHTML = STATE.ads.map(ad => `
    <div class="ad-card" style="margin-top:10px;">
      <b>${escapeHtml(ad.title)}</b> — ${escapeHtml(ad.text)}
      <div><button class="btn-secondary" style="margin-top:6px;" onclick="deleteAd(${ad.id})">O‘chirish</button></div>
    </div>
  `).join("");
}

function saveDonate() {
  STATE.donate.card = document.getElementById("aCard").value.trim() || STATE.donate.card;
  STATE.donate.holder = document.getElementById("aHolder").value.trim();
  STATE.donate.note = document.getElementById("aNote").value.trim();
  saveData();
  toast("Karta raqami yangilandi!");
}

function addAd() {
  const title = document.getElementById("adTitle").value.trim();
  const text = document.getElementById("adText").value.trim();
  const link = document.getElementById("adLink").value.trim();
  if (!title || !text) return toast("Sarlavha va matnni kiriting!");
  const nextId = STATE.ads.length ? Math.max(...STATE.ads.map(a => a.id)) + 1 : 1;
  STATE.ads.unshift({ id: nextId, title, text, link });
  saveData();
  document.getElementById("adTitle").value = "";
  document.getElementById("adText").value = "";
  document.getElementById("adLink").value = "";
  toast("Reklama qo'shildi!");
  renderAdmin();
  renderAds();
}

function deleteAd(id) {
  STATE.ads = STATE.ads.filter(a => a.id !== id);
  saveData();
  toast("O'chirildi");
  renderAdmin();
  renderAds();
}

renderAds();
renderWorks();
