import requests
from models import Painting, Provenance
from utils import extract_year, is_19th_20th_century, get_century
from .base_client import BaseAPIClient


class DPLAClient(BaseAPIClient):
    """
    Search DPLA (Digital Public Library of America) API for artworks and cultural items.
    DPLA aggregates data from 3000+ libraries, archives, and museums.
    Free API: https://api.dp.la/v2/items
    """

    BASE_URL = "https://api.dp.la/v2/items"
    # Free API key from: https://dp.la/info/developers/
    API_KEY = "6ab48ab6b2f2481d91a25f1df6eefb54"  # Demo key - register your own for production
    SOURCE = "DPLA"

    def search(self, query, start_year=1800, end_year=1999, object_type="painting", limit=50):
        """
        Search DPLA for artworks matching the query.
        
        Args:
            query: Search term
            start_year: Minimum year
            end_year: Maximum year
            object_type: Type of object (painting, drawing, sculpture, etc.)
            limit: Maximum results to return
        
        Returns:
            List of Painting objects
        """
        try:
            params = {
                "q": query,
                "api_key": self.API_KEY,
                "page_size": min(limit, 100),  # DPLA max is 100
                "filter": "type:image",  # Only images
            }

            response = requests.get(self.BASE_URL, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()

            paintings = []
            if "docs" in data:
                for item in data["docs"][:limit]:
                    painting = self._parse_item(item, start_year, end_year, object_type)
                    if painting:
                        paintings.append(painting)

            return paintings

        except Exception as e:
            print(f"Error searching DPLA: {e}")
            return []

    def _parse_item(self, item, start_year, end_year, object_type):
        """
        Parse DPLA item into Painting object.
        
        Args:
            item: Raw DPLA item data
            start_year: Minimum year filter
            end_year: Maximum year filter
            object_type: Type filter
        
        Returns:
            Painting object or None if doesn't match criteria
        """
        try:
            # Extract basic info
            item_id = item.get("id", "")
            title = item.get("title", "Unknown")
            
            # Get artist
            creator = item.get("creator", [])
            if isinstance(creator, list):
                artist = creator[0] if creator else "Unknown"
            else:
                artist = creator if creator else "Unknown"

            # Get date
            date_field = item.get("date", item.get("sourceResource", {}).get("date", ""))
            if isinstance(date_field, list):
                date_field = date_field[0] if date_field else ""
            
            date_str = str(date_field) if date_field else ""
            year = extract_year(date_str) if date_str else None

            # Filter by date range
            if not year or year < start_year or year > end_year:
                return None

            # Get type
            obj_type = item.get("type", "artwork")
            if isinstance(obj_type, list):
                obj_type = obj_type[0] if obj_type else "artwork"

            # Check if it's a painting
            if not self._is_painting(obj_type, title):
                return None

            # Get image URL
            image_url = ""
            if "preview" in item:
                image_url = item["preview"]
            elif "isShownAt" in item:
                image_url = item["isShownAt"]

            # Get description
            description = item.get("description", "")
            if isinstance(description, list):
                description = description[0] if description else ""

            # Get source URL
            source_url = item.get("isShownAt", f"https://dp.la/items/{item_id}")

            # Get provenance data
            provenance = self._get_provenance(item)

            # Get medium
            medium = "Unknown"
            if "medium" in item:
                med = item["medium"]
                medium = med[0] if isinstance(med, list) else med

            # Create Painting object
            painting = Painting(
                id=item_id,
                title=title,
                artist=artist,
                date=date_str,
                date_range=None,
                object_type=obj_type,
                medium=medium,
                dimensions=None,
                description=description,
                image_url=image_url,
                provenance=provenance,
                source_museum=self.SOURCE,
                source_url=source_url,
                keywords=[object_type] if object_type else [],
                century=get_century(year) if year else None,
            )

            return painting

        except Exception as e:
            print(f"Error parsing DPLA item: {e}")
            return None

    def _is_painting(self, obj_type, title):
        """
        Check if object is a painting.
        
        Args:
            obj_type: Object type from API
            title: Artwork title
        
        Returns:
            True if likely a painting, False otherwise
        """
        painting_keywords = ["painting", "oil", "canvas", "portrait", "landscape", "still life", "watercolor", "acrylic"]
        type_lower = str(obj_type).lower()
        title_lower = str(title).lower()
        
        for keyword in painting_keywords:
            if keyword in type_lower or keyword in title_lower:
                return True
        
        return False

    def _get_provenance(self, item):
        """
        Extract provenance information from item.
        
        Args:
            item: Raw item data from DPLA
        
        Returns:
            Provenance object or None
        """
        try:
            source = item.get("sourceResource", {})
            provenance_data = Provenance(
                acquisition_date=source.get("date"),
                former_owners=source.get("provenance", []),
                exhibition_history=source.get("exhibitionHistory", []),
                legal_status=source.get("rights", ["Unknown"])[0] if isinstance(source.get("rights"), list) else source.get("rights"),
            )
            return provenance_data if any([provenance_data.acquisition_date, provenance_data.former_owners]) else None
        except Exception:
            return None

    def get_provenance(self, painting_id):
        """
        Get detailed provenance information for a painting.
        
        Args:
            painting_id: ID of the painting from search results
        
        Returns:
            Provenance object with additional details
        """
        try:
            params = {"api_key": self.API_KEY}
            url = f"{self.BASE_URL}/{painting_id}"
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()

            if "docs" in data and data["docs"]:
                return self._get_provenance(data["docs"][0])
            return None

        except Exception as e:
            print(f"Error getting DPLA provenance: {e}")
            return None
