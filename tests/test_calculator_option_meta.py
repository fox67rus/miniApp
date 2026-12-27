"""Frontend option labels for additive deltas and price/days multipliers."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

CALCULATOR_JS = Path(__file__).resolve().parents[1] / "app" / "static" / "js" / "calculator.js"

NODE_SCRIPT = """
import { formatOptionMeta } from "./app/static/js/calculator.js";

const cases = [
  {
    name: "additive-option",
    option: {
      price_add_rub: 6000,
      price_multiplier: "1.00",
      days_add_min: 2,
      days_add_max: 3,
      days_multiplier: "1.00",
    },
  },
  {
    name: "urgent-start-multipliers",
    option: {
      price_add_rub: 0,
      price_multiplier: "1.25",
      days_add_min: 0,
      days_add_max: 0,
      days_multiplier: "0.75",
    },
  },
  {
    name: "delta-and-multiplier",
    option: {
      price_add_rub: 3000,
      price_multiplier: 1.25,
      days_add_min: 1,
      days_add_max: 2,
      days_multiplier: 0.75,
    },
  },
  {
    name: "zero-delta-without-multiplier",
    option: {
      price_add_rub: 0,
      price_multiplier: 1,
      days_add_min: 0,
      days_add_max: 0,
      days_multiplier: 1,
    },
  },
  {
    name: "price-increase-only",
    option: {
      price_add_rub: 0,
      price_multiplier: 1.1,
      days_add_min: 0,
      days_add_max: 0,
      days_multiplier: 1,
    },
  },
  {
    name: "days-discount-only",
    option: {
      price_add_rub: 0,
      price_multiplier: 1,
      days_add_min: 0,
      days_add_max: 0,
      days_multiplier: 0.8,
    },
  },
];

const result = Object.fromEntries(
  cases.map((item) => [item.name, formatOptionMeta(item.option)]),
);
console.log(JSON.stringify(result));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node is required")
def test_format_option_meta_covers_deltas_and_multipliers() -> None:
    completed = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_SCRIPT],
        check=False,
        capture_output=True,
        text=True,
        cwd=CALCULATOR_JS.parents[3],
    )
    assert completed.returncode == 0, completed.stderr
    labels = json.loads(completed.stdout)

    assert labels["additive-option"] == "+6 000 ₽ · +2–3 раб. дней"
    assert labels["urgent-start-multipliers"] == "+25% к стоимости · −25% к сроку"
    assert labels["delta-and-multiplier"] == (
        "+3 000 ₽ · +25% к стоимости · +1–2 раб. дней · −25% к сроку"
    )
    assert labels["zero-delta-without-multiplier"] == "без доплаты"
    assert labels["price-increase-only"] == "+10% к стоимости"
    assert labels["days-discount-only"] == "без доплаты · −20% к сроку"
    assert "+0–0 раб. дней" not in labels["urgent-start-multipliers"]
    assert "без доплаты" not in labels["urgent-start-multipliers"]
