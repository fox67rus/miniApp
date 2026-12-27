import { formatDays, formatPrice } from "./calculator.js";
import { STATUS_LABELS, formatDate, statusBadge } from "./requests.js";

const FILTERS = [
  { value: "", label: "Все" },
  { value: "new", label: "Новые" },
  { value: "estimating", label: "На оценке" },
  { value: "in_progress", label: "В работе" },
  { value: "done", label: "Готово" },
  { value: "cancelled", label: "Отменена" },
];

function clientName(request) {
  if (request.username) {
    return `@${request.username}`;
  }
  return [request.first_name, request.last_name].filter(Boolean).join(" ") || "Клиент";
}

export function renderAdminInbox(root, state, handlers) {
  root.replaceChildren();
  const filters = document.createElement("div");
  filters.className = "filters";
  FILTERS.forEach((filter) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "filter-btn";
    if ((state.adminFilter || "") === filter.value) {
      button.classList.add("is-active");
    }
    button.textContent = filter.label;
    button.addEventListener("click", () => handlers.onFilter(filter.value));
    filters.append(button);
  });
  root.append(filters);

  if (state.adminError) {
    const error = document.createElement("p");
    error.className = "banner";
    error.textContent = state.adminError;
    root.append(error);
    return;
  }
  if (!state.adminRequests) {
    const loading = document.createElement("p");
    loading.className = "muted";
    loading.textContent = "Загружаем заявки…";
    root.append(loading);
    return;
  }
  if (!state.adminRequests.length) {
    const empty = document.createElement("p");
    empty.className = "muted";
    empty.textContent = "Заявок с этим фильтром нет.";
    root.append(empty);
    return;
  }

  const list = document.createElement("div");
  list.className = "stack";
  state.adminRequests.forEach((item) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "card request-row";
    const top = document.createElement("div");
    top.className = "row-top";
    const title = document.createElement("strong");
    title.textContent = `#${item.id} · ${item.service_title_snapshot}`;
    top.append(title, statusBadge(item.status));
    const meta = document.createElement("div");
    meta.className = "muted";
    meta.textContent = `${clientName(item)} · ${formatPrice(item.estimated_price_rub)} · ${formatDate(
      item.created_at,
    )}`;
    button.append(top, meta);
    button.addEventListener("click", () => handlers.onOpen(item.id));
    list.append(button);
  });
  root.append(list);
}

export function renderAdminDetail(root, state, handlers) {
  root.replaceChildren();
  const request = state.adminDetail;
  if (!request) {
    const loading = document.createElement("p");
    loading.className = "muted";
    loading.textContent = "Загружаем заявку…";
    root.append(loading);
    return;
  }

  const card = document.createElement("div");
  card.className = "card stack";
  const top = document.createElement("div");
  top.className = "row-top";
  const title = document.createElement("strong");
  title.textContent = `#${request.id} · ${request.service_title_snapshot}`;
  top.append(title, statusBadge(request.status));

  const client = document.createElement("div");
  client.textContent = `Клиент: ${clientName(request)}`;
  const chat = document.createElement("a");
  chat.href = `tg://user?id=${request.telegram_id}`;
  chat.textContent = "Открыть чат в Telegram";

  const price = document.createElement("div");
  price.textContent = `${formatPrice(request.estimated_price_rub)} · ${formatDays(
    request.estimated_days_min,
    request.estimated_days_max,
  )}`;
  const options = document.createElement("div");
  const optionTitles = (request.selected_options_snapshot || []).map((item) => item.title);
  options.textContent = optionTitles.length ? optionTitles.join(", ") : "Опции не выбраны";
  const description = document.createElement("p");
  description.textContent = request.description;
  card.append(top, client, chat, price, options, description);
  if (request.extra_contact) {
    const extra = document.createElement("p");
    extra.textContent = `Доп. контакт: ${request.extra_contact}`;
    card.append(extra);
  }

  const statusLabel = document.createElement("label");
  statusLabel.textContent = "Статус";
  const select = document.createElement("select");
  select.id = "admin-status";
  Object.entries(STATUS_LABELS).forEach(([value, label]) => {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = label;
    option.selected = (state.adminForm.status || request.status) === value;
    select.append(option);
  });
  select.addEventListener("change", () => {
    state.adminForm.status = select.value;
  });
  statusLabel.append(select);

  const commentLabel = document.createElement("label");
  commentLabel.textContent = "Комментарий";
  const comment = document.createElement("textarea");
  comment.id = "admin-comment";
  comment.maxLength = 500;
  comment.value = state.adminForm.comment;
  comment.addEventListener("input", () => {
    state.adminForm.comment = comment.value;
  });
  commentLabel.append(comment);

  const save = document.createElement("button");
  save.type = "button";
  save.className = "primary-btn";
  save.id = "admin-save-status";
  save.textContent = "Сохранить статус";
  save.addEventListener("click", handlers.onSave);

  root.append(card, statusLabel, commentLabel, save);
}
