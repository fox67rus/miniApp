export const DISCLAIMER =
  "Расчёт ориентировочный, оплата в приложении не списывается. Точная стоимость и срок фиксируются после короткого брифа.";

export function formatAmount(value) {
  const number = Math.trunc(Number(value));
  const sign = number < 0 ? "-" : "";
  const digits = String(Math.abs(number));
  return `${sign}${digits.replace(/\B(?=(\d{3})+(?!\d))/g, " ")}`;
}

export function formatPrice(value) {
  return `от ${formatAmount(value)} ₽`;
}

export function formatDays(minDays, maxDays) {
  return `от ${minDays} до ${maxDays} раб. дней`;
}

function isNeutralMultiplier(value) {
  return Math.abs(Number(value) - 1) < 1e-9;
}

export function formatMultiplierPercent(multiplier) {
  const percent = Math.round((Number(multiplier) - 1) * 10000) / 100;
  const sign = percent > 0 ? "+" : "−";
  const absolute = Math.abs(percent);
  return `${sign}${absolute}%`;
}

export function formatOptionMeta(option) {
  const parts = [];
  const priceAdd = Number(option.price_add_rub) || 0;
  const priceMultiplier = Number(option.price_multiplier ?? 1);
  const daysAddMin = Number(option.days_add_min) || 0;
  const daysAddMax = Number(option.days_add_max) || 0;
  const daysMultiplier = Number(option.days_multiplier ?? 1);
  const hasPriceMultiplier = !isNeutralMultiplier(priceMultiplier);
  const hasDaysMultiplier = !isNeutralMultiplier(daysMultiplier);
  const hasDaysAdd = daysAddMin !== 0 || daysAddMax !== 0;

  if (priceAdd) {
    parts.push(`+${formatAmount(priceAdd)} ₽`);
  } else if (!hasPriceMultiplier) {
    parts.push("без доплаты");
  }
  if (hasPriceMultiplier) {
    parts.push(`${formatMultiplierPercent(priceMultiplier)} к стоимости`);
  }
  if (hasDaysAdd) {
    parts.push(`+${daysAddMin}–${daysAddMax} раб. дней`);
  }
  if (hasDaysMultiplier) {
    parts.push(`${formatMultiplierPercent(daysMultiplier)} к сроку`);
  }

  return parts.join(" · ");
}

export function isRecommended(option, serviceSlug) {
  if (!serviceSlug) {
    return false;
  }
  const slugs = option.applicable_service_slugs || [];
  return slugs.length === 0 || slugs.includes(serviceSlug);
}

export function computeEstimate(service, options) {
  let price = Number(service.base_price_rub);
  let daysMin = Number(service.base_days_min);
  let daysMax = Number(service.base_days_max);
  let priceMultiplier = 1;
  let daysMultiplier = 1;

  options.forEach((option) => {
    price += Number(option.price_add_rub);
    daysMin += Number(option.days_add_min);
    daysMax += Number(option.days_add_max);
    priceMultiplier *= Number(option.price_multiplier);
    daysMultiplier *= Number(option.days_multiplier);
  });

  price *= priceMultiplier;
  daysMin *= daysMultiplier;
  daysMax *= daysMultiplier;

  const estimatedPrice = Math.round(price / 500) * 500;
  let estimatedDaysMin = Math.max(2, Math.round(daysMin));
  let estimatedDaysMax = Math.max(2, Math.round(daysMax));
  if (estimatedDaysMax < estimatedDaysMin) {
    estimatedDaysMax = estimatedDaysMin;
  }

  return {
    estimated_price_rub: estimatedPrice,
    estimated_days_min: estimatedDaysMin,
    estimated_days_max: estimatedDaysMax,
  };
}

export function selectedOptions(catalog, selectedSlugs) {
  return catalog.options.filter((option) => selectedSlugs.includes(option.slug));
}

export function renderCalculator(root, state, handlers) {
  root.replaceChildren();
  if (state.catalogError) {
    const error = document.createElement("p");
    error.className = "banner";
    error.textContent = state.catalogError;
    root.append(error);
    return;
  }
  if (!state.catalog) {
    const loading = document.createElement("p");
    loading.className = "muted";
    loading.textContent = "Загружаем каталог…";
    root.append(loading);
    return;
  }

  const servicesTitle = document.createElement("h2");
  servicesTitle.textContent = "Тип проекта";
  const services = document.createElement("div");
  services.className = "stack";
  state.catalog.services.forEach((service) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "service";
    if (state.selectedServiceSlug === service.slug) {
      button.classList.add("is-selected");
    }
    const title = document.createElement("div");
    title.className = "service-title";
    title.textContent = `${service.emoji} ${service.title}`;
    const meta = document.createElement("div");
    meta.className = "muted";
    meta.textContent = `${formatPrice(service.base_price_rub)} · ${formatDays(
      service.base_days_min,
      service.base_days_max,
    )}`;
    const description = document.createElement("div");
    description.className = "hint";
    description.textContent = service.short_description;
    button.append(title, meta, description);
    button.addEventListener("click", () => handlers.onSelectService(service.slug));
    services.append(button);
  });

  const optionsTitle = document.createElement("h2");
  optionsTitle.textContent = "Дополнительные опции";
  const options = document.createElement("div");
  options.className = "stack";
  state.catalog.options.forEach((option) => {
    const label = document.createElement("label");
    label.className = "option";
    const recommended = isRecommended(option, state.selectedServiceSlug);
    if (recommended) {
      label.classList.add("is-recommended");
    }
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.className = "option-check";
    checkbox.checked = state.selectedOptionSlugs.includes(option.slug);
    checkbox.addEventListener("change", () => handlers.onToggleOption(option.slug));
    const body = document.createElement("div");
    body.className = "option-body";
    const row = document.createElement("div");
    row.className = "option-title";
    const name = document.createElement("span");
    name.className = "option-name";
    name.textContent = option.title;
    row.append(name);
    if (recommended) {
      const badge = document.createElement("span");
      badge.className = "recommend";
      badge.textContent = "рекомендуем";
      row.append(badge);
    }
    const meta = document.createElement("div");
    meta.className = "muted";
    meta.textContent = formatOptionMeta(option);
    body.append(row, meta);
    label.append(checkbox, body);
    options.append(label);
  });

  root.append(servicesTitle, services, optionsTitle, options);

  if (state.selectedServiceSlug) {
    const service = state.catalog.services.find((item) => item.slug === state.selectedServiceSlug);
    const estimate = computeEstimate(
      service,
      selectedOptions(state.catalog, state.selectedOptionSlugs),
    );
    const box = document.createElement("div");
    box.className = "estimate";
    const price = document.createElement("strong");
    price.id = "estimate-price";
    price.textContent = formatPrice(estimate.estimated_price_rub);
    const days = document.createElement("div");
    days.id = "estimate-days";
    days.textContent = formatDays(estimate.estimated_days_min, estimate.estimated_days_max);
    box.append(price, days);
    root.append(box);
  }

  const disclaimer = document.createElement("p");
  disclaimer.className = "disclaimer";
  disclaimer.textContent = DISCLAIMER;
  root.append(disclaimer);
}
