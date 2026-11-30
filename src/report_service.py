"""Domain workflow for a periodic creator media report."""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class MediaSnapshot:
    period: str
    ingested_assets: int
    completed_jobs: int
    delivered_packages: int

    @property
    def publishable(self) -> bool:
        return (
            self.ingested_assets > 0
            and self.completed_jobs == self.ingested_assets
            and self.delivered_packages == self.ingested_assets
        )


def render_markdown(snapshot: MediaSnapshot) -> str:
    state = "publishable" if snapshot.publishable else "hold"
    return "\n".join(
        [
            f"# Media streaming report: {snapshot.period}",
            "",
            f"- Assets ingested: {snapshot.ingested_assets}",
            f"- Processing jobs completed: {snapshot.completed_jobs}",
            f"- Creator packages delivered: {snapshot.delivered_packages}",
            f"- Decision: **{state}**",
        ]
    )


class InfraiError(RuntimeError):
    """A business response from the Infrai envelope."""

    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiReportClient:
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    @classmethod
    def from_environment(cls) -> "InfraiReportClient":
        key = os.environ.get("INFRAI_API_KEY")
        if not key:
            raise RuntimeError("Set INFRAI_API_KEY before making an Infrai request")
        return cls(key)

    def _request(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        payload = json.dumps(body).encode("utf-8")
        request_id = hashlib.sha256(payload).hexdigest()[:32]
        request = Request(
            self.base_url + path,
            data=payload,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Idempotency-Key": request_id,
            },
        )
        for attempt in range(4):
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
                if status == 429 and attempt < 3:
                    time.sleep(float(error.headers.get("Retry-After", 2**attempt)))
                    continue
                raise InfraiError(envelope.get("error", {}).get("code", "REQUEST_REJECTED"), envelope.get("error"), status)
            except URLError as error:
                raise RuntimeError(f"Transport error: {error.reason}") from error
            if not envelope.get("ok"):
                detail = envelope.get("error", {})
                raise InfraiError(detail.get("code", "REQUEST_REJECTED"), detail, status)
            return envelope
        raise RuntimeError("Request retry budget exhausted")

    def generate_pdf(self, markdown: str) -> dict[str, Any]:
        return self._request(
            "/v1/pdf/generate",
            {"markdown": markdown, "page_size": "A4", "orientation": "portrait", "store": True},
        )

    def schedule_report(self, cron_expr: str, task_url: str) -> dict[str, Any]:
        return self._request("/v1/cron/create", {"cron_expr": cron_expr, "task": task_url})

    def publish_report(self, snapshot: MediaSnapshot, cron_expr: str, task_url: str) -> dict[str, Any]:
        document = self.generate_pdf(render_markdown(snapshot))
        schedule = self.schedule_report(cron_expr, task_url)
        return {"document": document, "schedule": schedule}
