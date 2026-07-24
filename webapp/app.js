const tg = window.Telegram.WebApp;
tg.ready();
tg.expand();

const state = {
  products: [],
  cart: {},
  view: "catalog",
  category: null,
  search: "",
  searchOpen: false,
  orders: null,
};

const el = {
  searchToggle: document.getElementById("search-toggle"),
  ordersToggle: document.getElementById("orders-toggle"),
  cartToggle: document.getElementById("cart-toggle"),
  cartBadge: document.getElementById("cart-badge"),
  searchBar: document.getElementById("search-bar"),
  searchInput: document.getElementById("search-input"),
  categories: document.getElementById("categories"),
  catalogView: document.getElementById("catalog-view"),
  products: document.getElementById("products"),
  catalogEmpty: document.getElementById("catalog-empty"),
  cartView: document.getElementById("cart-view"),
  cartItems: document.getElementById("cart-items"),
  cartEmpty: document.getElementById("cart-empty"),
  ordersView: document.getElementById("orders-view"),
  ordersList: document.getElementById("orders-list"),
  ordersEmpty: document.getElementById("orders-empty"),
};

function formatPrice(kopecks) {
  return `${Math.round(kopecks / 100)} ₽`;
}

function tileClass(productId) {
  return `tile-${productId % 6}`;
}

function cartCount() {
  return Object.values(state.cart).reduce((sum, qty) => sum + qty, 0);
}

function cartTotal() {
  return state.products.reduce((sum, product) => sum + (state.cart[product.id] || 0) * product.price, 0);
}

function setQty(productId, qty) {
  if (qty <= 0) {
    delete state.cart[productId];
  } else {
    state.cart[productId] = qty;
  }
  tg.HapticFeedback.impactOccurred("light");
  renderActiveView();
  updateCartBadge();
  updateMainButton();
}

function updateCartBadge() {
  const count = cartCount();
  el.cartBadge.hidden = count === 0;
  el.cartBadge.textContent = count > 99 ? "99+" : String(count);
}

function updateMainButton() {
  const showCheckout = (state.view === "catalog" || state.view === "cart") && cartCount() > 0;
  if (!showCheckout) {
    tg.MainButton.hide();
    return;
  }
  tg.MainButton.setText(`Оформить заказ · ${formatPrice(cartTotal())}`);
  tg.MainButton.show();
}

// --- Каталог ---

function renderSkeletons() {
  el.products.innerHTML = Array.from({ length: 6 }, () => '<div class="skeleton"></div>').join("");
}

function renderCategories() {
  const categories = [...new Set(state.products.map((p) => p.category))];
  el.categories.innerHTML = "";

  const allChip = makeChip("Все", state.category === null, () => selectCategory(null));
  el.categories.appendChild(allChip);

  for (const category of categories) {
    el.categories.appendChild(makeChip(category, state.category === category, () => selectCategory(category)));
  }
}

function makeChip(label, active, onClick) {
  const chip = document.createElement("button");
  chip.className = `chip${active ? " active" : ""}`;
  chip.textContent = label;
  chip.addEventListener("click", onClick);
  return chip;
}

function selectCategory(category) {
  state.category = category;
  tg.HapticFeedback.selectionChanged();
  renderCategories();
  renderCatalog();
}

function filteredProducts() {
  const query = state.search.trim().toLowerCase();
  return state.products.filter((product) => {
    const matchesCategory = state.category === null || product.category === state.category;
    const matchesSearch = !query || product.title.toLowerCase().includes(query);
    return matchesCategory && matchesSearch;
  });
}

function renderCatalog() {
  const items = filteredProducts();
  el.products.innerHTML = "";
  el.catalogEmpty.hidden = items.length > 0;

  for (const product of items) {
    const qty = state.cart[product.id] || 0;

    const card = document.createElement("div");
    card.className = "card";
    card.innerHTML = `
      <div class="card-tile ${tileClass(product.id)}">${product.emoji}</div>
      <div class="card-body">
        <h2>${product.title}</h2>
        <p>${product.description}</p>
        <div class="price">${formatPrice(product.price)}</div>
        <div class="qty">
          <button data-action="dec" aria-label="Меньше">−</button>
          <span>${qty}</span>
          <button data-action="inc" aria-label="Больше">+</button>
        </div>
      </div>
    `;

    card.querySelector('[data-action="inc"]').addEventListener("click", () => setQty(product.id, qty + 1));
    card.querySelector('[data-action="dec"]').addEventListener("click", () => setQty(product.id, qty - 1));

    el.products.appendChild(card);
  }
}

async function loadProducts() {
  renderSkeletons();
  const response = await fetch("/api/products");
  state.products = await response.json();
  renderCategories();
  renderCatalog();
  updateMainButton();
}

// --- Корзина ---

function renderCart() {
  const entries = Object.entries(state.cart).filter(([, qty]) => qty > 0);
  el.cartItems.innerHTML = "";
  el.cartEmpty.hidden = entries.length > 0;

  for (const [productId, qty] of entries) {
    const product = state.products.find((p) => p.id === Number(productId));
    if (!product) continue;

    const row = document.createElement("div");
    row.className = "cart-item";
    row.innerHTML = `
      <div class="cart-item-tile ${tileClass(product.id)}">${product.emoji}</div>
      <div class="cart-item-info">
        <h3>${product.title}</h3>
        <div class="subtotal">${qty} × ${formatPrice(product.price)} = ${formatPrice(qty * product.price)}</div>
      </div>
      <div class="qty">
        <button data-action="dec" aria-label="Меньше">−</button>
        <span>${qty}</span>
        <button data-action="inc" aria-label="Больше">+</button>
      </div>
    `;

    row.querySelector('[data-action="inc"]').addEventListener("click", () => setQty(product.id, qty + 1));
    row.querySelector('[data-action="dec"]').addEventListener("click", () => setQty(product.id, qty - 1));

    el.cartItems.appendChild(row);
  }
}

// --- История заказов ---

const STATUS_LABELS = { new: "В обработке", done: "Выполнен" };

function renderOrders() {
  el.ordersList.innerHTML = "";

  if (!state.orders || state.orders.length === 0) {
    el.ordersEmpty.hidden = !state.orders;
    return;
  }
  el.ordersEmpty.hidden = true;

  for (const order of state.orders) {
    const itemsSummary = order.items.map((item) => `${item.qty} × ${item.title}`).join(", ");
    const date = new Date(order.created_at.replace(" ", "T") + "Z").toLocaleDateString("ru-RU");

    const card = document.createElement("div");
    card.className = "order-card";
    card.innerHTML = `
      <div class="order-card-header">
        <strong>Заказ №${order.id}</strong>
        <span class="status-pill ${order.status}">${STATUS_LABELS[order.status] || order.status}</span>
      </div>
      <p>${itemsSummary}</p>
      <p>${date}</p>
      <div class="order-total">${formatPrice(order.total)}</div>
    `;
    el.ordersList.appendChild(card);
  }
}

async function loadOrders() {
  el.ordersList.innerHTML = "";
  el.ordersEmpty.hidden = true;

  const response = await fetch(`/api/orders/mine?init_data=${encodeURIComponent(tg.initData)}`);
  state.orders = response.ok ? await response.json() : [];
  renderOrders();
}

// --- Навигация между экранами ---

function renderActiveView() {
  if (state.view === "catalog") renderCatalog();
  if (state.view === "cart") renderCart();
  if (state.view === "orders") renderOrders();
}

function switchView(view) {
  state.view = view;

  el.catalogView.hidden = view !== "catalog";
  el.cartView.hidden = view !== "cart";
  el.ordersView.hidden = view !== "orders";
  el.searchBar.hidden = view !== "catalog" || !state.searchOpen;
  el.categories.hidden = view !== "catalog";

  if (view === "catalog") {
    tg.BackButton.hide();
    renderCatalog();
  } else {
    tg.BackButton.show();
  }

  if (view === "cart") renderCart();
  if (view === "orders") loadOrders();

  updateMainButton();
}

tg.BackButton.onClick(() => switchView("catalog"));

el.cartToggle.addEventListener("click", () => switchView(state.view === "cart" ? "catalog" : "cart"));
el.ordersToggle.addEventListener("click", () => switchView(state.view === "orders" ? "catalog" : "orders"));

el.searchToggle.addEventListener("click", () => {
  state.searchOpen = !state.searchOpen;
  el.searchBar.hidden = !state.searchOpen;
  if (state.searchOpen) el.searchInput.focus();
});

el.searchInput.addEventListener("input", (event) => {
  state.search = event.target.value;
  renderCatalog();
});

// --- Оформление заказа ---

async function submitOrder() {
  const items = Object.entries(state.cart)
    .filter(([, qty]) => qty > 0)
    .map(([productId, qty]) => ({ product_id: Number(productId), qty }));

  tg.MainButton.showProgress();

  try {
    const response = await fetch("/api/order", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ init_data: tg.initData, items }),
    });

    if (!response.ok) {
      const error = await response.json();
      tg.HapticFeedback.notificationOccurred("error");
      tg.showAlert(error.error || "Не удалось оформить заказ");
      return;
    }

    state.cart = {};
    state.orders = null;
    updateCartBadge();
    tg.HapticFeedback.notificationOccurred("success");
    tg.showAlert("Заказ оформлен! Мы свяжемся с вами в Telegram.", () => switchView("catalog"));
  } finally {
    tg.MainButton.hideProgress();
  }
}

tg.MainButton.onClick(submitOrder);

loadProducts();
