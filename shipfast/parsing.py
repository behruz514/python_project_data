"""T1–T3: parsing helpers. Rules: TASKS.md and DATASET.md."""
from __future__ import annotations

import datetime as dt
import re
from decimal import Decimal, InvalidOperation

def parse_amount(value) -> Decimal | None:
    if value is None:
        return None

    text = str(value).strip().lower()

    if text in ("", "-", "n/a", "na", "null", "none"):
        return None

    text = re.sub(r"\s+|\$|so'm|som|uzs|usd|kzt", "", text)

    if "," in text and "." in text:
        sep = "," if text.rfind(",") > text.rfind(".") else "."
        group = "." if sep == "," else ","

        pattern = rf"-?[0-9]{{1,3}}(?:{re.escape(group)}[0-9]{{3}})+{re.escape(sep)}[0-9]{{1,2}}"

        if not re.fullmatch(pattern, text):
            raise ValueError("Invalid amount")

        text = text.replace(group, "").replace(sep, ".")

    elif "," in text or "." in text:
        sep = "," if "," in text else "."
        parts = text.split(sep)

        if len(parts) == 2 and len(parts[-1]) in (1, 2):
            text = text.replace(sep, ".")
        else:
            pattern = rf"-?[0-9]{{1,3}}(?:{re.escape(sep)}[0-9]{{3}})+"

            if not re.fullmatch(pattern, text):
                raise ValueError("Invalid amount")

            text = text.replace(sep, "")

    if not re.fullmatch(r"-?[0-9]+(?:\.[0-9]{1,2})?", text):
        raise ValueError("Invalid amount")
    try:
        amount = Decimal(text)

        if not amount.is_finite():
            raise ValueError("Invalid amount")

        return amount.quantize(Decimal("0.01"))

    except InvalidOperation:
        raise ValueError("Invalid amount")


def parse_datetime(value) -> dt.datetime | None:
    """T2. Any supported timestamp -> NAIVE datetime in Tashkent local time (UTC+5). None if empty."""
    raise NotImplementedError


def parse_date(value) -> dt.date | None:
    """T2. YYYY-MM-DD, DD.MM.YYYY or MM/DD/YYYY -> date. None if empty."""
    raise NotImplementedError


def parse_weight(value) -> float | None:
    """T3. '1.5', '1,5', '2.25 kg', '1500g' -> kilograms rounded to 3 decimals. None if empty."""
    raise NotImplementedError


def normalize_phone(value) -> str | None:
    """T3. Any Uzbek phone spelling -> '+998XXXXXXXXX', or None if it isn't a valid Uzbek number."""
    raise NotImplementedError
