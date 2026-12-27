import { formatDays, formatPrice } from "./calculator.js";

export const STATUS_LABELS = {
  new: "Новая",
  estimating: "На оценке",
  in_progress: "В работе",
  done: "Готово",
  cancelled: "Отменена",
};

export function statusBadge(status) {
  const badge = document.createElement("span");
  badge.className = `badge badge-${status}`;
  badge.textContent = STATUS_LABELS[status] || status;
  return badge;
}

export function formatDate(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString("ru-RU");
}

export function contactLabel(profile) {
  if (!profile) {
    return "Контакт появится после входа через Telegram";
  }
  if (profile.username) {
    return `@${profile.username}`;
  }
  return [profile.first_name, profile.last_name].filter(Boolean).join(" ") || "Профиль Telegram";
}

export const DESCRIPTION_MIN_LENGTH = 10;
export const DESCRIPTION_MAX_LENGTH = 1500;
export const DESCRIPTION_ERROR_TEXT = "Опишите задачу — минимум 10 символов";

export function clearDescriptionError(state) {
  state.form.descriptionError = "";
  const field = document.getElementById("form-description");
  const error = document.getElementById("form-description-error");
  if (field) {
    field.classList.remove("is-invalid");
    field.removeAttribute("aria-invalid");
  }
  if (error) {
    error.hidden = true;
    error.textContent = "";
  }
}

export function showDescriptionError(state, message = DESCRIPTION_ERROR_TEXT) {
  state.form.descriptionError = message;
  const field = document.getElementById("form-description");
  const error = document.getElementById("form-description-error");
  if (error) {
    error.hidden = false;
    error.textContent = message;
  }
  if (!field) {
    return;
  }
  field.classList.add("is-invalid");
  field.setAttribute("aria-invalid", "true");
  field.focus();
  field.scrollIntoView({ block: "center", behavior: "smooth" });
}

export function renderForm(root, state) {
  const descriptionValue = state.form.description;
  const extraValue = state.form.extraContact;
  root.replaceChildren();

  const summary = document.createElement("div");
  summary.className = "card stack";
  const service = state.catalog.services.find((item) => item.slug === state.selectedServiceSlug);
  const title = document.createElement("strong");
  title.textContent = service ? service.title : "Тип проекта";
  const options = document.createElement("div");
  options.className = "muted";
  const selected = state.catalog.options.filter((item) =>
    state.selectedOptionSlugs.includes(item.slug),
  );
  options.textContent = selected.length
    ? selected.map((item) => item.title).join(", ")
    : "Опции не выбраны";
  const price = document.createElement("div");
  price.textContent = state.estimate ? formatPrice(state.estimate.estimated_price_rub) : "";
  summary.append(title, options, price);

  const contact = document.createElement("p");
  contact.className = "muted";
  contact.textContent = `Контакт: ${contactLabel(state.profile)}`;

  const descriptionLabel = document.createElement("label");
  descriptionLabel.htmlFor = "form-description";
  const descriptionCaption = document.createElement("span");
  descriptionCaption.textContent = "Описание задачи *";
  const description = document.createElement("textarea");
  description.id = "form-description";
  description.maxLength = DESCRIPTION_MAX_LENGTH;
  description.required = true;
  description.setAttribute("aria-required", "true");
  description.setAttribute("aria-describedby", "form-description-error");
  description.value = descriptionValue;
  description.placeholder = "Кратко опишите задачу, от 10 символов";
  const descriptionError = document.createElement("p");
  descriptionError.id = "form-description-error";
  descriptionError.className = "field-error";
  descriptionError.hidden = !state.form.descriptionError;
  descriptionError.textContent = state.form.descriptionError || "";
  if (state.form.descriptionError) {
    description.classList.add("is-invalid");
    description.setAttribute("aria-invalid", "true");
  }
  description.addEventListener("input", () => {
    state.form.description = description.value;
    if (state.form.descriptionError) {
      clearDescriptionError(state);
    }
  });
  descriptionLabel.append(descriptionCaption, description, descriptionError);

  const extraLabel = document.createElement("label");
  extraLabel.htmlFor = "form-extra-contact";
  const extraCaption = document.createElement("span");
  extraCaption.textContent = "Дополнительный контакт (необязательно)";
  const extra = document.createElement("input");
  extra.id = "form-extra-contact";
  extra.maxLength = 200;
  extra.value = extraValue;
  extra.placeholder = "Телефон, email или ссылка";
  extra.addEventListener("input", () => {
    state.form.extraContact = extra.value;
  });
  extraLabel.append(extraCaption, extra);

  root.append(summary, contact, descriptionLabel, extraLabel);
}

export function renderMyRequests(root, state, handlers) {
  root.replaceChildren();
  const toolbar = document.createElement("div");
  toolbar.className = "row-top";
  const refresh = document.createElement("button");
  refresh.type = "button";
  refresh.className = "card-btn";
  refresh.textContent = "Обновить";
  refresh.addEventListener("click", handlers.onRefresh);
  toolbar.append(refresh);
  root.append(toolbar);

  if (state.myRequestsError) {
    const error = document.createElement("p");
    error.className = "banner";
    error.textContent = state.myRequestsError;
    root.append(error);
    return;
  }
  if (!state.myRequests) {
    const loading = document.createElement("p");
    loading.className = "muted";
    loading.textContent = "Загружаем заявки…";
    root.append(loading);
    return;
  }
  if (!state.myRequests.length) {
    const empty = document.createElement("p");
    empty.className = "muted";
    empty.textContent = "Заявок пока нет.";
    root.append(empty);
    return;
  }

  const list = document.createElement("div");
  list.className = "stack";
  state.myRequests.forEach((item) => {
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
    meta.textContent = `${formatPrice(item.estimated_price_rub)} · ${formatDate(item.created_at)}`;
    button.append(top, meta);
    button.addEventListener("click", () => handlers.onOpen(item.id));
    list.append(button);
  });
  root.append(list);
}

export function renderRequestDetail(root, request) {
  root.replaceChildren();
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

  card.append(top, price, options, description);
  if (request.admin_comment) {
    const comment = document.createElement("p");
    comment.textContent = `Комментарий исполнителя: ${request.admin_comment}`;
    card.append(comment);
  }
  root.append(card);
}
