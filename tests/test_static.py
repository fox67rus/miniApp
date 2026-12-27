"""Mini App shell and static asset tests."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_index_serves_mini_app_shell(api_client: AsyncClient) -> None:
    response = await api_client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    body = response.text
    assert "https://telegram.org/js/telegram-web-app.js" in body
    assert "/static/js/app.js" in body
    assert "Все заявки" in body


@pytest.mark.asyncio
async def test_static_theme_css_is_served(api_client: AsyncClient) -> None:
    css = await api_client.get("/static/css/styles.css")
    assert css.status_code == 200
    assert "--tg-theme-bg-color" in css.text
    assert "cursor: pointer" in css.text
    assert "--font-sans" in css.text
    assert "white-space: nowrap" in css.text
    assert "align-self: flex-start" in css.text


@pytest.mark.asyncio
async def test_calculator_script_is_served(api_client: AsyncClient) -> None:
    js = await api_client.get("/static/js/calculator.js")
    assert js.status_code == 200
    assert "рекомендуем" in js.text
    assert "Math.round(price / 500) * 500" in js.text
    assert "formatAmount" in js.text
    assert "formatOptionMeta" in js.text
    assert "к стоимости" in js.text
    assert "к сроку" in js.text
    assert r"\B(?=(\d{3})+(?!\d))" in js.text
    assert "`${add} · +${option.days_add_min}–${option.days_add_max} раб. дней`" not in js.text


@pytest.mark.asyncio
async def test_request_form_marks_required_description(api_client: AsyncClient) -> None:
    js = await api_client.get("/static/js/requests.js")
    css = await api_client.get("/static/css/styles.css")
    app_js = await api_client.get("/static/js/app.js")
    assert js.status_code == 200
    assert css.status_code == 200
    assert app_js.status_code == 200
    assert "Описание задачи *" in js.text
    assert "Дополнительный контакт (необязательно)" in js.text
    assert "Опишите задачу — минимум 10 символов" in js.text
    assert "showDescriptionError" in js.text
    assert "scrollIntoView" in js.text
    assert ".is-invalid" in css.text
    assert "showDescriptionError" in app_js.text
