"""
Getty Research Institute client (scaffold)

This client is a lightweight scaffold to integrate the Getty Research Institute
collection API. The Getty has several services with different endpoints and
authentication; provide the appropriate `api_base_url` (full search endpoint)
and optional `api_key` when instantiating.

If you supply no `api_base_url` the client will return no results and act as a
disabled placeholder.
"""
from typing import List, Optional
import requests

from api_clients.base_client import BaseAPIClient
from models import Painting, Provenance


class GettyResearchInstituteClient(BaseAPIClient):
    """Simple scaffold client for Getty Research Institute APIs."""

    def __init__(self, api_base_url: Optional[str] = None, api_key: Optional[str] = None):
        self.api_base_url = api_base_url
        self.api_key = api_key

    def search(self, query: str) -> List[Painting]:
        """Perform a search against the configured Getty endpoint.

        This implementation is intentionally permissive and will attempt a GET
        request to `api_base_url` with `q` set to the query string. The client
        will try to parse a common `results` list in the JSON response; otherwise
        it will return an empty list.
        """
        if not self.api_base_url:
            return []

        try:
            params = {"q": query}
            headers = {}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"

            resp = requests.get(self.api_base_url, params=params, headers=headers, timeout=10)
            resp.raise_for_status()
            payload = resp.json()

            items = []
            if isinstance(payload, dict) and "results" in payload and isinstance(payload["results"], list):
                items = payload["results"]
            elif isinstance(payload, list):
                items = payload
            else:
                # Unknown format
                return []

            paintings = []
            for it in items:
                title = it.get("title") or it.get("objectName") or "Untitled"
                artist = it.get("artist") or it.get("maker") or "Unknown"
                source_id = str(it.get("id") or it.get("objectID") or it.get("_id") or title)[:120]
                image = it.get("image") or it.get("images") or it.get("webImage")
                image_url = None
                if isinstance(image, dict):
                    image_url = image.get("url") or image.get("guid")
                elif isinstance(image, str):
                    image_url = image

                date = None
                try:
                    year = it.get("date") or it.get("year")
                    if isinstance(year, int):
                        date = year
                    elif isinstance(year, str) and year.isdigit():
                        date = int(year)
                except Exception:
                    date = None

                painting = Painting(
                    id=f"getty_{source_id}",
                    title=title,
                    artist=artist,
                    date=date,
                    date_range=None,
                    object_type=it.get("objectType") or it.get("type") or "painting",
                    medium=it.get("medium"),
                    dimensions=it.get("dimensions"),
                    description=it.get("description") or it.get("creditLine"),
                    image_url=image_url,
                    provenance=None,
                    source_museum="getty",
                    source_url=it.get("url") or it.get("objectURL") or self.api_base_url,
                )
                paintings.append(painting)

            return paintings

        except Exception:
            return []

    def get_provenance(self, painting_id: str) -> Optional[dict]:
        # Getty endpoints differ; the user should provide a direct object endpoint
        # if provenance lookup is required. Return None for now.
        return None

    def filter_paintings(self, paintings: List[Painting], *args, **kwargs):
        # Reuse base implementation if available
        try:
            return super().filter_paintings(paintings, *args, **kwargs)
        except Exception:
            return paintings

    def close(self):
        return
