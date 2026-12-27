const tg = window.Telegram ? window.Telegram.WebApp : null;

let mainHandler = null;
let backHandler = null;

function applyTheme() {
  const scheme = tg && tg.colorScheme ? tg.colorScheme : "light";
  document.documentElement.dataset.colorScheme = scheme;
  const theme = (tg && tg.themeParams) || {};
  const root = document.documentElement.style;
  const map = {
    bg_color: "--tg-theme-bg-color",
    secondary_bg_color: "--tg-theme-secondary-bg-color",
    text_color: "--tg-theme-text-color",
    hint_color: "--tg-theme-hint-color",
    button_color: "--tg-theme-button-color",
    button_text_color: "--tg-theme-button-text-color",
    section_bg_color: "--tg-theme-section-bg-color",
    section_separator_color: "--tg-theme-section-separator-color",
    destructive_text_color: "--tg-theme-destructive-text-color",
  };
  Object.entries(map).forEach(([key, cssVar]) => {
    if (theme[key]) {
      root.setProperty(cssVar, theme[key]);
    }
  });
}

export function initTelegram() {
  applyTheme();
  if (!tg) {
    return;
  }
  tg.ready();
  tg.expand();
  tg.onEvent("themeChanged", applyTheme);
}

export function getInitData() {
  return tg && tg.initData ? tg.initData : "";
}

export function isTelegramClient() {
  return Boolean(tg && tg.platform && tg.platform !== "unknown");
}

export function setMainButton({ text, visible, onClick }) {
  if (tg && tg.MainButton) {
    if (mainHandler) {
      tg.MainButton.offClick(mainHandler);
      mainHandler = null;
    }
    tg.MainButton.hideProgress();
    if (!visible) {
      tg.MainButton.hide();
    } else {
      tg.MainButton.setText(text);
      if (onClick) {
        mainHandler = onClick;
        tg.MainButton.onClick(mainHandler);
      }
      tg.MainButton.show();
    }
  }

  const fallback = document.getElementById("fallback-main");
  if (!fallback) {
    return;
  }
  fallback.onclick = null;
  if (!visible || isTelegramClient()) {
    fallback.hidden = true;
    return;
  }
  fallback.hidden = false;
  fallback.textContent = text;
  fallback.onclick = onClick || null;
}

export function showMainProgress() {
  if (tg && tg.MainButton) {
    tg.MainButton.showProgress();
  }
  const fallback = document.getElementById("fallback-main");
  if (fallback) {
    fallback.disabled = true;
  }
}

export function hideMainProgress() {
  if (tg && tg.MainButton) {
    tg.MainButton.hideProgress();
  }
  const fallback = document.getElementById("fallback-main");
  if (fallback) {
    fallback.disabled = false;
  }
}

export function setBackButton({ visible, onClick }) {
  if (tg && tg.BackButton) {
    if (backHandler) {
      tg.BackButton.offClick(backHandler);
      backHandler = null;
    }
    if (!visible) {
      tg.BackButton.hide();
    } else {
      if (onClick) {
        backHandler = onClick;
        tg.BackButton.onClick(backHandler);
      }
      tg.BackButton.show();
    }
  }

  const fallback = document.getElementById("fallback-back");
  if (!fallback) {
    return;
  }
  fallback.onclick = null;
  if (!visible || isTelegramClient()) {
    fallback.hidden = true;
    return;
  }
  fallback.hidden = false;
  fallback.onclick = onClick || null;
}
