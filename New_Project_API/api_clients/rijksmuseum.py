import requests
from models import Painting, Provenance
from utils import extract_year, is_19th_20th_century, get_century
from .base_client import BaseAPIClient


class RijksmuseumClient(BaseAPIClient):
    """
    Search Rijksmuseum API for artworks from Amsterdam's famous collection.
    The Rijksmuseum holds over 700,000 objects dating from the Middle Ages to the present day.
    Free API: https://data.rijksmuseum.nl/object-metadata/api/
    """

    BASE_URL = "https://data.rijksmuseum.nl/object-metadata/api/"
    # Free API key from: https://data.rijksmuseum.nl/object-metadata/api/
    API_KEY = "fqStyzpH"  # Demo key - register your own for production
    SOURCE = "Rijksmuseum"

    def search(self, query, start_year=1800, end_year=1999, object_type="painting", limit=50):
        """
        Search Rijksmuseum for artworks matching the query.
        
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
                "query": query,
                "format": "json",
                "imgonly": True,  # Only items with images
                "ps": min(limit, 100),  # Results per search
                "p": 0,  # Page number
            }

            response = requests.get(self.BASE_URL, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()

            paintings = []
            if "results" in data:
                for item in data["results"][:limit]:
                    painting = self._parse_item(item, start_year, end_year, object_type)
                    if painting:
                        paintings.append(painting)

            return paintings

        except Exception as e:
            print(f"Error searching Rijksmuseum: {e}")
            return []

    def _parse_item(self, item, start_year, end_year, object_type):
        """
        Parse Rijksmuseum item into Painting object.
        
        Args:
            item: Raw Rijksmuseum item data
            start_year: Minimum year filter
            end_year: Maximum year filter
            object_type: Type filter
        
        Returns:
            Painting object or None if doesn't match criteria
        """
        try:
            # Extract basic info
            item_id = item.get("objectNumber", "")
            title = item.get("title", "Unknown")
            
            # Get artist
            artist = item.get("principalMaker", "Unknown")
            if isinstance(artist, dict):
                artist = artist.get("name", "Unknown")

            # Get date
            date_field = item.get("objectBeginDate", item.get("dated", ""))
            date_str = str(date_field) if date_field else ""
            year = extract_year(date_str) if date_str else None

            # Filter by date range
            if not year or year < start_year or year > end_year:
                return None

            # Get object type
            obj_type = item.get("objectTypes", [])
            if isinstance(obj_type, list):
                obj_type = obj_type[0] if obj_type else "artwork"

            # Check if it's a painting
            if not self._is_painting(obj_type, title, item):
                return None

            # Get image URL
            image_url = ""
            if "webImage" in item and item["webImage"]:
                image_url = item["webImage"].get("url", "")

            # Get description
            description = item.get("description", "")

            # Get source URL
            source_url = f"https://www.rijksmuseum.nl/en/rijksstudio/artworks/{item_id}"

            # Get provenance data
            provenance = self._get_provenance(item)

            # Get medium
            medium = "Unknown"
            if "materials" in item and isinstance(item["materials"], list) and item["materials"]:
                medium = item["materials"][0]

            # Create Painting object
            painting = Painting(
                id=item_id,
                title=title,
                artist=artist,
                date=date_str,
                date_range=None,
                object_type=obj_type,
                medium=medium,
                dimensions=item.get("physicalMedium", "Unknown"),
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
            print(f"Error parsing Rijksmuseum item: {e}")
            return None

    def _is_painting(self, obj_type, title, item):
        """
        Check if object is a painting.
        
        Args:
            obj_type: Object type from API
            title: Artwork title
            item: Full item data
        
        Returns:
            True if likely a painting, False otherwise
        """
        painting_keywords = ["painting", "oil", "canvas", "portrait", "landscape", "still life", "watercolor", "acrylic"]
        
        type_lower = str(obj_type).lower()
        title_lower = str(title).lower()
        
        for keyword in painting_keywords:
            if keyword in type_lower or keyword in title_lower:
                return True
        
        # Also check materials
        materials = item.get("materials", [])
        if isinstance(materials, list):
            materials_str = " ".join(materials).lower()
            for keyword in painting_keywords:
                if keyword in materials_str:
                    return True
        
        return False

    def _get_provenance(self, item):
        """
        Extract provenance information from item.
        
        Args:
            item: Raw item data from Rijksmuseum
        
        Returns:
            Provenance object or None
        """
        try:
            provenance_data = Provenance(
                acquisition_date=item.get("objectBeginDate"),
                former_owners=item.get("provenance", []),
                exhibition_history=item.get("exhibitions", []),
                legal_status=item.get("acquisitionMethod", "Unknown"),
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
            params = {"format": "json"}
            url = f"{self.BASE_URL}rkd-artists/json/{painting_id}"
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()

            if "result" in data:
                return self._get_provenance(data["result"])
            return None

        except Exception as e:
            print(f"Error getting Rijksmuseum provenance: {e}")
            return None
