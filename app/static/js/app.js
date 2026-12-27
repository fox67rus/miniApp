import {
  createRequest,
  getAdminRequest,
  getAdminRequests,
  getCalculatorConfig,
  getMe,
  getMyRequest,
  getMyRequests,
  updateAdminStatus,
} from "./api.js";
import { renderAdminDetail, renderAdminInbox } from "./admin.js";
import {
  computeEstimate,
  formatPrice,
  renderCalculator,
  selectedOptions,
} from "./calculator.js";
import {
  DESCRIPTION_MAX_LENGTH,
  DESCRIPTION_MIN_LENGTH,
  renderForm,
  renderMyRequests,
  renderRequestDetail,
  showDescriptionError,
} from "./requests.js";
import {
  hideMainProgress,
  initTelegram,
  setBackButton,
  setMainButton,
  showMainProgress,
} from "./tg.js";

const screens = {
  calculator: document.getElementById("screen-calculator"),
  form: document.getElementById("screen-form"),
  "my-requests": document.getElementById("screen-my-requests"),
  "request-detail": document.getElementById("screen-request-detail"),
  admin: document.getElementById("screen-admin"),
  "admin-detail": document.getElementById("screen-admin-detail"),
};

const state = {
  screen: "calculator",
  catalog: null,
  catalogError: "",
  selectedServiceSlug: "",
  selectedOptionSlugs: [],
  estimate: null,
  profile: null,
  profileError: "",
  form: { description: "", extraContact: "", descriptionError: "" },
  myRequests: null,
  myRequestsError: "",
  requestDetail: null,
  adminRequests: null,
  adminError: "",
  adminFilter: "",
  adminDetail: null,
  adminForm: { status: "", comment: "" },
};

function showBanner(message) {
  const banner = document.getElementById("banner");
  if (!message) {
    banner.hidden = true;
    banner.textContent = "";
    return;
  }
  banner.hidden = false;
  banner.textContent = message;
}

function currentEstimate() {
  if (!state.catalog || !state.selectedServiceSlug) {
    return null;
  }
  const service = state.catalog.services.find((item) => item.slug === state.selectedServiceSlug);
  return computeEstimate(service, selectedOptions(state.catalog, state.selectedOptionSlugs));
}

function setScreen(screen) {
  state.screen = screen;
  Object.entries(screens).forEach(([name, node]) => {
    node.hidden = name !== screen;
  });
  const titles = {
    calculator: "Калькулятор",
    form: "Заявка",
    "my-requests": "Мои заявки",
    "request-detail": "Заявка",
    admin: "Все заявки",
    "admin-detail": "Заявка",
  };
  document.getElementById("screen-title").textContent = titles[screen];
  document.querySelectorAll(".tab").forEach((tab) => {
    const rootTabs = {
      calculator: "calculator",
      form: "calculator",
      "my-requests": "my-requests",
      "request-detail": "my-requests",
      admin: "admin",
      "admin-detail": "admin",
    };
    tab.classList.toggle("is-active", tab.dataset.tab === rootTabs[screen]);
  });
  document.getElementById("tabs").hidden = !["calculator", "my-requests", "admin"].includes(screen);
  bindChrome();
  render();
}

function bindChrome() {
  const nested = ["form", "request-detail", "admin-detail"].includes(state.screen);
  setBackButton({
    visible: nested,
    onClick: goBack,
  });

  if (state.screen === "calculator" && state.selectedServiceSlug && state.estimate) {
    setMainButton({
      visible: true,
      text: `Оформить заявку · ${formatPrice(state.estimate.estimated_price_rub)}`,
      onClick: openForm,
    });
    return;
  }
  if (state.screen === "form") {
    setMainButton({
      visible: true,
      text: "Отправить заявку",
      onClick: submitForm,
    });
    return;
  }
  setMainButton({ visible: false, text: "", onClick: null });
}

function goBack() {
  if (state.screen === "form") {
    setScreen("calculator");
    return;
  }
  if (state.screen === "request-detail") {
    setScreen("my-requests");
    return;
  }
  if (state.screen === "admin-detail") {
    setScreen("admin");
  }
}

function render() {
  if (state.screen === "calculator") {
    renderCalculator(screens.calculator, state, {
      onSelectService: (slug) => {
        state.selectedServiceSlug = slug;
        state.estimate = currentEstimate();
        bindChrome();
        render();
      },
      onToggleOption: (slug) => {
        if (state.selectedOptionSlugs.includes(slug)) {
          state.selectedOptionSlugs = state.selectedOptionSlugs.filter((item) => item !== slug);
        } else {
          state.selectedOptionSlugs = [...state.selectedOptionSlugs, slug];
        }
        state.estimate = currentEstimate();
        bindChrome();
        render();
      },
    });
    return;
  }
  if (state.screen === "form") {
    renderForm(screens.form, state);
    return;
  }
  if (state.screen === "my-requests") {
    renderMyRequests(screens["my-requests"], state, {
      onRefresh: loadMyRequests,
      onOpen: openMyRequest,
    });
    return;
  }
  if (state.screen === "request-detail") {
    renderRequestDetail(screens["request-detail"], state.requestDetail);
    return;
  }
  if (state.screen === "admin") {
    renderAdminInbox(screens.admin, state, {
      onFilter: (value) => {
        state.adminFilter = value;
        loadAdminRequests();
      },
      onOpen: openAdminRequest,
    });
    return;
  }
  if (state.screen === "admin-detail") {
    renderAdminDetail(screens["admin-detail"], state, { onSave: saveAdminStatus });
  }
}

async function loadCatalog() {
  try {
    state.catalog = await getCalculatorConfig();
    state.catalogError = "";
  } catch (error) {
    state.catalogError = error.message;
  }
  render();
}

async function loadProfile() {
  try {
    state.profile = await getMe();
    state.profileError = "";
    const adminTab = document.getElementById("admin-tab");
    adminTab.hidden = state.profile.role !== "admin";
  } catch (error) {
    state.profile = null;
    state.profileError = error.message;
    document.getElementById("admin-tab").hidden = true;
  }
}

async function openForm() {
  await loadProfile();
  setScreen("form");
}

async function submitForm() {
  const description = state.form.description.trim();
  if (description.length < DESCRIPTION_MIN_LENGTH) {
    hideMainProgress();
    showBanner("");
    showDescriptionError(state);
    return;
  }
  if (description.length > DESCRIPTION_MAX_LENGTH) {
    hideMainProgress();
    showBanner("");
    showDescriptionError(state, "Описание задачи должно содержать не больше 1500 символов.");
    return;
  }
  showMainProgress();
  showBanner("");
  try {
    await createRequest({
      service_slug: state.selectedServiceSlug,
      option_slugs: state.selectedOptionSlugs,
      description,
      extra_contact: state.form.extraContact.trim() || null,
    });
    state.form = { description: "", extraContact: "", descriptionError: "" };
    hideMainProgress();
    await loadMyRequests();
    setScreen("my-requests");
  } catch (error) {
    hideMainProgress();
    showBanner(error.message);
    renderForm(screens.form, state);
  }
}

async function loadMyRequests() {
  state.myRequestsError = "";
  try {
    state.myRequests = await getMyRequests();
  } catch (error) {
    state.myRequests = null;
    state.myRequestsError = error.message;
  }
  if (state.screen === "my-requests") {
    render();
  }
}

async function openMyRequest(id) {
  state.requestDetail = null;
  setScreen("request-detail");
  try {
    state.requestDetail = await getMyRequest(id);
    render();
  } catch (error) {
    showBanner(error.message);
  }
}

async function loadAdminRequests() {
  state.adminError = "";
  try {
    state.adminRequests = await getAdminRequests(state.adminFilter);
  } catch (error) {
    state.adminRequests = null;
    state.adminError = error.message;
  }
  if (state.screen === "admin") {
    render();
  }
}

async function openAdminRequest(id) {
  state.adminDetail = null;
  setScreen("admin-detail");
  try {
    state.adminDetail = await getAdminRequest(id);
    state.adminForm = {
      status: state.adminDetail.status,
      comment: state.adminDetail.admin_comment || "",
    };
    render();
  } catch (error) {
    showBanner(error.message);
  }
}

async function saveAdminStatus() {
  if (!state.adminDetail) {
    return;
  }
  showBanner("");
  try {
    state.adminDetail = await updateAdminStatus(state.adminDetail.id, {
      status: state.adminForm.status || state.adminDetail.status,
      admin_comment: state.adminForm.comment.trim() || null,
    });
    state.adminForm.comment = state.adminDetail.admin_comment || "";
    showBanner("Статус сохранён.");
    render();
  } catch (error) {
    showBanner(error.message);
  }
}

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", async () => {
    showBanner("");
    if (tab.dataset.tab === "calculator") {
      setScreen("calculator");
      return;
    }
    if (tab.dataset.tab === "my-requests") {
      setScreen("my-requests");
      await loadMyRequests();
      return;
    }
    if (tab.dataset.tab === "admin") {
      setScreen("admin");
      await loadAdminRequests();
    }
  });
});

initTelegram();
setScreen("calculator");
loadCatalog();
loadProfile();
