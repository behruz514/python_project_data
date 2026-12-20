"""T7: client for the ShipFast partner API."""
from __future__ import annotations

import datetime as dt
import time
import requests


class ApiError(Exception):

    def __init__(self, status, message=""):
        super().__init__(f"API error {status}: {message}")
        self.status = status


class ApiClient:

    def __init__(
        self, base_url, api_key, timeout=2.0,
        max_retries=4, backoff=0.5, sleep=time.sleep
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff = backoff
        self.sleep = sleep
        self._rates_cache = {}

    def get_json(self, path, params=None):

        retry_statuses = {429, 500, 502, 503, 504}

        for attempt in range(self.max_retries + 1):

            delay = self.backoff * 2 ** attempt

            try:
                response = requests.get(
                    self.base_url + path,
                    headers={"X-API-Key": self.api_key},
                    params=params,
                    timeout=self.timeout
                )

            except (
                requests.exceptions.Timeout,
                requests.exceptions.ConnectionError
            ) as e:

                if attempt == self.max_retries:
                    raise ApiError(None, str(e)) from e

            else:

                status = response.status_code

                if status == 200:
                    return response.json()

                if status not in retry_statuses:
                    raise ApiError(status)

                if attempt == self.max_retries:
                    raise ApiError(status)

                retry_after = response.headers.get(
                    "Retry-After"
                )

                if retry_after is not None:
                    delay = float(retry_after)

            self.sleep(delay)

    def get_rates(self, day: dt.date) -> dict:

        if day in self._rates_cache:
            return self._rates_cache[day]

        for i in range(8):

            current_day = day - dt.timedelta(days=i)

            try:
                data = self.get_json(
                    "/rates",
                    params={"date": current_day.isoformat()}
                )

                rates = data["rates"]
                self._rates_cache[day] = rates

                return rates

            except ApiError as e:

                if e.status != 404 or i == 7:
                    raise

    def get_rate(self, day: dt.date, currency: str) -> float:

        currency = currency.strip().upper()

        if currency == "USD":
            return 1.0

        rates = self.get_rates(day)

        return float(rates[currency])

    def get_all_customers(self) -> list:

        customers = []
        page = 1

        while page is not None:

            data = self.get_json(
                "/customers",
                params={"page": page}
            )

            customers.extend(data["items"])

            page = data["next_page"]

        return customers