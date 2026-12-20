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
    if value is None:
        return None

    text = str(value).strip()

    if not text:
        return None

    tashkent = dt.timezone(dt.timedelta(hours=5))

    if re.fullmatch(r"[0-9]{9,11}", text):
        return dt.datetime.fromtimestamp(
            int(text), tz=tashkent
        ).replace(tzinfo=None)

    if re.fullmatch(
        r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}"
        r"(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})?",
        text
    ):
        result = dt.datetime.fromisoformat(
            text.replace("Z", "+00:00")
        )

        if result.tzinfo is not None:
            result = result.astimezone(tashkent)

        return result.replace(tzinfo=None)

    formats = [
        "%d.%m.%Y %H:%M",
        "%d.%m.%Y %H:%M:%S",
        "%m/%d/%Y %H:%M",
        "%m/%d/%Y %H:%M:%S"
    ]

    for fmt in formats:
        try:
            return dt.datetime.strptime(text, fmt)
        except ValueError:
            continue

    raise ValueError("Invalid datetime")


def parse_date(value) -> dt.date | None:
    if value is None:
        return None

    text = str(value).strip()

    if not text:
        return None

    formats = [
        "%Y-%m-%d",
        "%d.%m.%Y",
        "%m/%d/%Y"
    ]

    for fmt in formats:
        try:
            return dt.datetime.strptime(text, fmt).date()
        except ValueError:
            continue

    raise ValueError("Invalid date")




def parse_weight(value) -> float | None:
    if value is None:
        return None

    text = str(value).strip().lower()
    text = text.replace(",", ".")

    if not text:
        return None

    if text.endswith("kg"):
        text = text[:-2].strip()
        return round(float(text), 3)

    if text.endswith("g"):
        text = text[:-1].strip()
        return round(float(text) / 1000, 3)

    return round(float(text), 3)

def normalize_phone(value) -> str | None:
    if value is None:
        return None

    digits = re.sub(r"\D", "", str(value))

    if len(digits) == 9:
        return "+998" + digits

    if len(digits) == 12 and digits.startswith("998"):
        return "+" + digits

    return None


    if len(digits) == 10 and digits.startswith("8"):
        return "+998" + digits[1:]
   
