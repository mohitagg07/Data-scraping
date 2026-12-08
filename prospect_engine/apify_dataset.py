"""Import records from an already-created, authorised Apify dataset.

This adapter fetches dataset items only. It does not launch or configure actors.
The registry must separately document that the actor/output licence permits the
specific MBA-marketing use and sharing with the named client.
"""
from __future__ import annotations

import os
from typing import Any, Iterator
from urllib.parse import quote

import requests

API_ROOT = "https://api.apify.com/v2/datasets"


class ApifyDatasetError(RuntimeError):
    pass


class ApifyDatasetClient:
    def __init__(self, token: str, session: requests.Session | None = None) -> None:
        if not token.strip():
            raise ApifyDatasetError("APIFY_API_TOKEN is required")
        self.session = session or requests.Session()
        self.headers = {"Authorization": f"Bearer {token}"}

    def iter_items(self, dataset_id: str, page_size: int = 1000) -> Iterator[dict[str, Any]]:
        dataset_id = dataset_id.strip()
        if not dataset_id or len(dataset_id) > 256:
            raise ApifyDatasetError("A valid dataset_id is required")
        if page_size < 1 or page_size > 10000:
            raise ApifyDatasetError("page_size must be between 1 and 10000")
        offset = 0
        url = f"{API_ROOT}/{quote(dataset_id, safe='~')}/items"
        while True:
            try:
                response = self.session.get(
                    url,
                    headers=self.headers,
                    params={"format": "json", "clean": "true", "offset": offset, "limit": page_size},
                    timeout=60,
                )
            except requests.RequestException as exc:
                raise ApifyDatasetError(f"Apify request failed: {exc}") from exc
            if response.status_code in (401, 403):
                raise ApifyDatasetError("Apify rejected the token or dataset access")
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, list):
                raise ApifyDatasetError("Apify dataset endpoint returned a non-list JSON response")
            if not payload:
                break
            for item in payload:
                if isinstance(item, dict):
                    yield item
            offset += len(payload)
            if len(payload) < page_size:
                break


def fetch_apify_dataset(source: dict[str, Any]) -> list[dict[str, Any]]:
    token = os.environ.get("APIFY_API_TOKEN", "")
    dataset_id = str(source.get("dataset_id", ""))
    page_size = int(source.get("page_size", 1000))
    client = ApifyDatasetClient(token)
    rows = list(client.iter_items(dataset_id, page_size=page_size))
    record_id_field = str(source.get("record_id_field", "id"))
    for row in rows:
        if record_id_field in row and "source_record_id" not in row:
            row["source_record_id"] = row.get(record_id_field, "")
    return rows
