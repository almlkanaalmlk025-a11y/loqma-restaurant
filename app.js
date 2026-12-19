const menuGrid = document.getElementById("menu-grid");
const cartPanel = document.getElementById("cart-panel");
const overlay = document.getElementById("overlay");
const cart = new Map();
let menuItems = [];

async function request(url, options = {}) {
  const response = await fetch(url, { headers: { "Content-Type": "application/json" }, ...options });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "حصل خطأ، حاول مرة تانية.");
  return data;
}
function money(value) { return `${value} جنيه`; }
function toast(text) {
  const el = document.getElementById("toast");
  el.textContent = text; el.classList.add("show");
  setTimeout(() => el.classList.remove("show"), 2300);
}
function renderMenu(category = "الكل") {
  const shown = category === "الكل" ? menuItems : menuItems.filter(x => x.category === category);
  menuGrid.innerHTML = "";
  shown.forEach(item => {
    const card = document.createElement("article");
    card.className = "menu-card";
    card.innerHTML = `<div class="food-pic">${item.emoji}${item.tag ? `<span class="tag">${item.tag}</span>` : ""}</div>
      <div class="menu-info"><span class="category">${item.category}</span><h3>${item.name}</h3>
      <p>${item.description}</p><div class="menu-bottom"><span class="price">${money(item.price)} <small>/ القطعة</small></span>
      <button class="add-btn" aria-label="إضافة ${item.name}" data-add="${item.id}">+</button></div></div>`;
    menuGrid.appendChild(card);
  });
}
async function loadMenu() {
  try { menuItems = await request("/api/menu"); renderMenu(); }
  catch (e) { menuGrid.textContent = e.message; }
}
document.getElementById("filters").addEventListener("click", e => {
  const button = e.target.closest("button[data-category]");
  if (!button) return;
  document.querySelectorAll(".filters button").forEach(b => b.classList.remove("active"));
  button.classList.add("active"); renderMenu(button.dataset.category);
});
menuGrid.addEventListener("click", e => {
  const button = e.target.closest("[data-add]");
  if (!button) return;
  const id = Number(button.dataset.add);
  cart.set(id, (cart.get(id) || 0) + 1);
  renderCart(); toast("اتضاف للسلة ✓");
});
function total() {
  return [...cart.entries()].reduce((sum, [id, qty]) => sum + menuItems.find(x => x.id === id).price * qty, 0);
}
function renderCart() {
  const count = [...cart.values()].reduce((a,b) => a+b, 0);
  document.getElementById("cart-count").textContent = count;
  document.getElementById("cart-total").textContent = money(total());
  document.getElementById("modal-total").textContent = money(total());
  const holder = document.getElementById("cart-items");
  if (!count) { holder.innerHTML = '<p class="empty">السلة لسه فاضية. اختار حاجة بتحبها!</p>'; return; }
  holder.innerHTML = "";
  cart.forEach((qty, id) => {
    const item = menuItems.find(x => x.id === id);
    const row = document.createElement("div"); row.className = "cart-row";
    row.innerHTML = `<span class="cart-emoji">${item.emoji}</span><div class="cart-row-info"><b>${item.name}</b><small>${money(item.price)} × ${qty}</small></div>
      <div class="qty"><button data-minus="${id}">−</button><b>${qty}</b><button data-plus="${id}">+</button></div>`;
    holder.appendChild(row);
  });
}
document.getElementById("cart-items").addEventListener("click", e => {
  const plus = e.target.closest("[data-plus]"), minus = e.target.closest("[data-minus]");
  if (plus) { const id = Number(plus.dataset.plus); cart.set(id, cart.get(id)+1); }
  if (minus) { const id = Number(minus.dataset.minus), qty = cart.get(id)-1; if (qty <= 0) cart.delete(id); else cart.set(id, qty); }
  renderCart();
});
function openCart() { cartPanel.classList.add("open"); overlay.classList.add("open"); }
function closeCart() { cartPanel.classList.remove("open"); overlay.classList.remove("open"); }
document.getElementById("cart-open").addEventListener("click", openCart);
document.getElementById("cart-close").addEventListener("click", closeCart);
overlay.addEventListener("click", closeCart);
document.getElementById("checkout").addEventListener("click", () => {
  if (!cart.size) { toast("السلة فاضية، اختار أكلك الأول"); return; }
  closeCart(); document.getElementById("order-modal").classList.add("open");
});
function closeModal() { document.getElementById("order-modal").classList.remove("open"); }
document.getElementById("modal-close").addEventListener("click", closeModal);
document.getElementById("order-form").addEventListener("submit", async e => {
  e.preventDefault();
  const form = new FormData(e.currentTarget);
  const result = document.getElementById("order-result");
  result.className = ""; result.textContent = "جاري تسجيل الطلب...";
  const items = [...cart.entries()].map(([menu_id, quantity]) => ({ menu_id, quantity }));
  try {
    const data = await request("/api/orders", { method: "POST", body: JSON.stringify({
      customer_name: form.get("customer_name"), phone: form.get("phone"),
      address: form.get("address"), notes: form.get("notes"), items
    })});
    result.className = "ok";
    result.textContent = `✓ ${data.message} رقم طلبك #${data.order_id}، الإجمالي ${money(data.total)}.`;
    cart.clear(); renderCart(); e.currentTarget.reset(); toast("طلبك اتسجل بنجاح");
  } catch (err) { result.className = "err"; result.textContent = err.message; }
});
document.getElementById("chat-form").addEventListener("submit", async e => {
  e.preventDefault();
  const input = document.getElementById("chat-input"), message = input.value.trim();
  if (!message) return;
  input.value = ""; await sendQuestion(message);
});
async function sendQuestion(question) {
  const body = document.getElementById("chat-body");
  const user = document.createElement("div"); user.className = "bubble user"; user.textContent = question; body.appendChild(user);
  try {
    const data = await request("/api/chat", { method: "POST", body: JSON.stringify({ message: question }) });
    const bot = document.createElement("div"); bot.className = "bubble bot"; bot.textContent = data.answer; body.appendChild(bot);
  } catch {
    const bot = document.createElement("div"); bot.className = "bubble bot"; bot.textContent = "في مشكلة في الاتصال. جرب تاني."; body.appendChild(bot);
  }
  body.scrollTop = body.scrollHeight;
}
document.querySelectorAll("[data-q]").forEach(button => button.addEventListener("click", () => sendQuestion(button.dataset.q)));
loadMenu(); renderCart();
