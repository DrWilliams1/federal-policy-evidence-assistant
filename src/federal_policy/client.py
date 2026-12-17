"""Small keyless HTTP client with timeouts, bounded retries, and source allowlisting."""
from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import json
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .config import USER_AGENT

ALLOWED_HOSTS = {"www.federalregister.gov", "federalregister.gov"}


def validate_source_url(url: str) -> str:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS or parsed.username or parsed.password or parsed.port not in (None, 443):
        raise ValueError("Only HTTPS Federal Register source URLs can be fetched")
    return url


class SourceRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_source_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class FederalRegisterClient:
    def __init__(self, timeout: float = 25, retries: int = 3, min_interval: float = 0.35,
                 sleep=time.sleep, opener=None):
        self.timeout, self.retries, self.min_interval = timeout, retries, min_interval
        self.sleep = sleep
        self.opener = opener or build_opener(SourceRedirectHandler())
        self.last_request = 0.0
        self.request_count = 0

    @staticmethod
    def retry_delay(header: str | None, attempt: int) -> float:
        default = min(2 ** (attempt + 1), 20)
        if not header:
            return default
        try:
            return max(0.0, min(float(header), 30.0))
        except ValueError:
            try:
                date = parsedate_to_datetime(header)
                if date.tzinfo is None:
                    date = date.replace(tzinfo=timezone.utc)
                return max(0.0, min((date - datetime.now(timezone.utc)).total_seconds(), 30.0))
            except (ValueError, TypeError):
                return default

    def get(self, url: str, max_bytes: int = 8_000_000) -> bytes:
        validate_source_url(url)
        for attempt in range(self.retries + 1):
            delay = self.min_interval - (time.monotonic() - self.last_request)
            if delay > 0:
                self.sleep(delay)
            self.last_request = time.monotonic()
            self.request_count += 1
            request = Request(url, headers={"User-Agent": USER_AGENT,
                                           "Accept": "application/json, application/xml, text/html;q=0.8"})
            try:
                with self.opener.open(request, timeout=self.timeout) as response:
                    validate_source_url(response.geturl())
                    raw = response.read(max_bytes + 1)
                if len(raw) > max_bytes:
                    raise ValueError("Source response exceeds the configured byte limit")
                return raw
            except HTTPError as error:
                if error.code not in {429, 500, 502, 503, 504} or attempt >= self.retries:
                    raise
                self.sleep(self.retry_delay(error.headers.get("Retry-After"), attempt))
            except (URLError, TimeoutError):
                if attempt >= self.retries:
                    raise
                self.sleep(self.retry_delay(None, attempt))
        raise RuntimeError("Retry loop ended unexpectedly")

    def get_json(self, url: str) -> dict:
        data = json.loads(self.get(url).decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("API response is not a JSON object")
        return data

