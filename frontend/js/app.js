// Page logic: reads the form, draws the table, handles clicks.
// All HTTP calls go through api.js.

import * as api from "./api.js";
import { logout, requireLogin } from "./auth.js";
import { CURRENCY, LOCALE, PAGE_SIZE } from "./config.js";

const priceFormat = new Intl.NumberFormat(LOCALE, { style: "currency", currency: CURRENCY });

// ---- Page state ------------------------------------------------------------
const state = {
  editingId: null, // null = form is in "add" mode
  offset: 0,
  statusFilter: "",
  products: new Map(), // id -> product, for the rows currently shown
};

// ---- Elements --------------------------------------------------------------
const form = document.querySelector("#product-form");
const formTitle = document.querySelector("#form-title");
const cancelButton = document.querySelector("#cancel-button");
const formErrors = document.querySelector("#form-errors");
const notice = document.querySelector("#notice");
const tableBody = document.querySelector("#product-rows");
const listMessage = document.querySelector("#list-message");
const statusFilter = document.querySelector("#status-filter");
const prevButton = document.querySelector("#prev-page");
const nextButton = document.querySelector("#next-page");
const pageLabel = document.querySelector("#page-label");
const userMenu = document.querySelector("#user-menu");
const userEmail = document.querySelector("#user-email");
const logoutButton = document.querySelector("#logout-button");

// ---- Messages --------------------------------------------------------------
function showErrors(messages) {
  formErrors.replaceChildren(
    ...messages.map((text) => {
      const li = document.createElement("li");
      li.textContent = text;
      return li;
    }),
  );
  formErrors.hidden = messages.length === 0;
}

let noticeTimer;
function showNotice(text) {
  notice.textContent = text;
  notice.hidden = false;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => (notice.hidden = true), 3000);
}

function messagesFrom(error) {
  return error instanceof api.ApiError ? error.messages : [String(error)];
}

// ---- Product list ----------------------------------------------------------
// Rows are built with createElement + textContent, never innerHTML, so a
// product name like "<script>..." is shown as text instead of being run (XSS).
function cell(text, className) {
  const td = document.createElement("td");
  td.textContent = text;
  if (className) td.className = className;
  return td;
}

function actionButton(label, action, id, className) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  button.dataset.action = action;
  button.dataset.id = id;
  button.className = className;
  return button;
}

function renderRow(product) {
  const tr = document.createElement("tr");
  const statusCell = cell("");
  const badge = document.createElement("span");
  badge.className = `badge badge-${product.status}`;
  badge.textContent = product.status;
  statusCell.append(badge);

  const actions = document.createElement("td");
  actions.className = "actions";
  actions.append(
    actionButton("Edit", "edit", product.id, "secondary"),
    actionButton("Delete", "delete", product.id, "danger"),
  );

  tr.append(
    cell(product.id, "num"),
    cell(product.name),
    cell(product.description ?? "", "muted"),
    cell(priceFormat.format(product.price), "num"),
    statusCell,
    actions,
  );
  return tr;
}

async function loadProducts() {
  listMessage.hidden = true;
  try {
    const products = await api.listProducts({
      status: state.statusFilter,
      limit: PAGE_SIZE,
      offset: state.offset,
    });

    // If we deleted the last item on a page, step back a page.
    if (products.length === 0 && state.offset > 0) {
      state.offset = Math.max(0, state.offset - PAGE_SIZE);
      return loadProducts();
    }

    state.products = new Map(products.map((p) => [p.id, p]));
    tableBody.replaceChildren(...products.map(renderRow));

    if (products.length === 0) {
      listMessage.textContent = "No products yet. Add one above.";
      listMessage.hidden = false;
    }
    pageLabel.textContent = `Page ${state.offset / PAGE_SIZE + 1}`;
    prevButton.disabled = state.offset === 0;
    // A short page means there is nothing after it.
    nextButton.disabled = products.length < PAGE_SIZE;
  } catch (error) {
    tableBody.replaceChildren();
    listMessage.textContent = messagesFrom(error).join(" ");
    listMessage.hidden = false;
  }
}

// ---- Form ------------------------------------------------------------------
function readForm() {
  const data = new FormData(form);
  const description = data.get("description").trim();
  return {
    name: data.get("name").trim(),
    description: description === "" ? null : description,
    // Sent as a string ("19.99"): the backend parses it into an exact Decimal,
    // avoiding floating-point rounding.
    price: data.get("price"),
    status: data.get("status"),
  };
}

function setAddMode() {
  state.editingId = null;
  form.reset();
  formTitle.textContent = "Add product";
  cancelButton.hidden = true;
  showErrors([]);
}

function setEditMode(product) {
  state.editingId = product.id;
  form.elements.name.value = product.name;
  form.elements.description.value = product.description ?? "";
  form.elements.price.value = product.price;
  form.elements.status.value = product.status;
  formTitle.textContent = `Edit product #${product.id}`;
  cancelButton.hidden = false;
  showErrors([]);
  form.elements.name.focus();
}

form.addEventListener("submit", async (event) => {
  event.preventDefault(); // stop the browser's default full-page form submit
  const product = readForm();
  const saveButton = form.querySelector("button[type=submit]");
  saveButton.disabled = true;
  try {
    if (state.editingId === null) {
      const created = await api.createProduct(product);
      showNotice(`Added "${created.name}".`);
    } else {
      const updated = await api.updateProduct(state.editingId, product);
      showNotice(`Saved "${updated.name}".`);
    }
    setAddMode();
    await loadProducts();
  } catch (error) {
    showErrors(messagesFrom(error));
  } finally {
    saveButton.disabled = false;
  }
});

cancelButton.addEventListener("click", setAddMode);

// ---- Table actions (one listener for all rows: "event delegation") ---------
tableBody.addEventListener("click", async (event) => {
  const button = event.target.closest("button[data-action]");
  if (!button) return;
  const product = state.products.get(Number(button.dataset.id));
  if (!product) return;

  if (button.dataset.action === "edit") {
    setEditMode(product);
    form.scrollIntoView({ behavior: "smooth" });
    return;
  }

  if (button.dataset.action === "delete") {
    if (!confirm(`Delete "${product.name}"?`)) return;
    try {
      await api.deleteProduct(product.id);
      if (state.editingId === product.id) setAddMode();
      showNotice(`Deleted "${product.name}".`);
    } catch (error) {
      // 404 means someone else already deleted it; refreshing fixes the view.
      showNotice(messagesFrom(error).join(" "));
    }
    await loadProducts();
  }
});

// ---- Filter and paging -----------------------------------------------------
statusFilter.addEventListener("change", () => {
  state.statusFilter = statusFilter.value;
  state.offset = 0;
  loadProducts();
});

prevButton.addEventListener("click", () => {
  state.offset = Math.max(0, state.offset - PAGE_SIZE);
  loadProducts();
});

nextButton.addEventListener("click", () => {
  state.offset += PAGE_SIZE;
  loadProducts();
});

logoutButton.addEventListener("click", logout);

// ---- Start -----------------------------------------------------------------
// 1. No token at all? requireLogin() redirects to the login page.
// 2. Token present: ask the API who it belongs to. If it's expired or invalid,
//    api.js gets a 401 and redirects to the login page.
async function start() {
  if (!requireLogin()) return;
  try {
    const user = await api.getCurrentUser();
    userEmail.textContent = `${user.email} · ${user.role}`;
    userMenu.hidden = false;
  } catch (error) {
    if (error instanceof api.ApiError && error.status === 401) return; // redirecting
    showNotice(messagesFrom(error).join(" "));
  }
  setAddMode();
  loadProducts();
}

start();
