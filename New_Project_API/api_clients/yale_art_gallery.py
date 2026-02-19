import requests
from models import Painting, Provenance
from utils import extract_year, artist_name_matches, get_century
from .base_client import BaseAPIClient


class YaleArtGalleryClient(BaseAPIClient):
    """
    Search Yale University Art Gallery API for artworks.
    Yale Art Gallery has 300,000+ objects and provides data through Linked.art.
    Free API: https://artgallery.yale.edu/collection
    """

    BASE_URL = "https://artgallery.yale.edu/api"
    SOURCE = "Yale University Art Gallery"

    def __init__(self):
        super().__init__(timeout=10)

    def search(self, query: str, **kwargs) -> list:
        """
        Search Yale Art Gallery for paintings/artworks.
        
        Args:
            query: Search term
            **kwargs: Additional parameters
        
        Returns:
            List of Painting objects
        """
        try:
            # Try several known endpoints and fall back gracefully if one fails.
            candidates = [
                f"{self.BASE_URL}/v1/artworks/search",
                "https://artgallery.yale.edu/collections/objects.json",
                "https://artgallery.yale.edu/collections/search.json",
                "https://artgallery.yale.edu/collections/objects"
            ]

            paintings = []
            params = {"query": query, "limit": 50}

            for url in candidates:
                try:
                    resp = self.session.get(url, params=params, timeout=self.timeout)
                    if resp.status_code != 200:
                        continue
                    data = resp.json()

                    # Prefer 'data' key if present
                    items = []
                    if isinstance(data, dict) and "data" in data and isinstance(data["data"], list):
                        items = data["data"]
                    elif isinstance(data, dict) and "results" in data and isinstance(data["results"], list):
                        items = data["results"]
                    elif isinstance(data, list):
                        items = data
                    elif isinstance(data, dict) and "objects" in data and isinstance(data["objects"], list):
                        items = data["objects"]
                    else:
                        # Unknown format for this endpoint — try next
                        continue

                    # Parse up to 50 items
                    for item in items[:50]:
                        painting = self._parse_item(item)
                        if painting:
                            paintings.append(painting)

                    # If we found any paintings, stop trying other endpoints
                    if paintings:
                        break

                except Exception:
                    # Try next candidate
                    continue
            
            return paintings
            
        except Exception as e:
            print(f"Error searching Yale Art Gallery: {e}")
            return []

    def _parse_item(self, item: dict) -> Painting or None:
        """
        Parse Yale artwork record into Painting object.
        
        Args:
            item: Raw Yale item data
        
        Returns:
            Painting object or None if doesn't match criteria
        """
        try:
            # Extract basic info
            item_id = item.get("id", "")
            title = item.get("title", "Unknown")
            
            # Get artist
            artist = "Unknown"
            if "artist_display" in item:
                artist = item["artist_display"]
            elif "artist" in item:
                artist_list = item["artist"]
                if isinstance(artist_list, list):
                    artist = artist_list[0].get("name", "Unknown") if artist_list else "Unknown"
                else:
                    artist = artist_list.get("name", "Unknown") if artist_list else "Unknown"
            
            # Extract date
            date_field = item.get("date_display", item.get("date", ""))
            if isinstance(date_field, list):
                date_field = date_field[0] if date_field else ""
            
            date_str = str(date_field) if date_field else ""
            year = extract_year(date_str) if date_str else None
            
            # Skip if no date
            if not year:
                return None
            
            # Get object type
            obj_type = item.get("object_type", item.get("type", "artwork"))
            if isinstance(obj_type, list):
                obj_type = obj_type[0] if obj_type else "artwork"
            
            # Check if it's a painting
            if not self._is_painting(obj_type, title):
                return None
            
            # Get image URL
            image_url = ""
            if "image_url" in item:
                image_url = item["image_url"]
            elif "thumbnail" in item:
                image_url = item["thumbnail"]
            
            # Get description
            description = item.get("description", item.get("summary", ""))
            if isinstance(description, list):
                description = description[0] if description else ""
            
            # Get source URL
            source_url = f"https://artgallery.yale.edu/collections/objects/{item_id}"
            if "web_url" in item:
                source_url = item["web_url"]
            
            # Get provenance data
            provenance = self._get_provenance(item)
            
            # Get medium/materials
            medium = "Unknown"
            if "medium" in item:
                med = item["medium"]
                if isinstance(med, list):
                    medium = med[0] if med else "Unknown"
                else:
                    medium = str(med) if med else "Unknown"
            
            # Get dimensions
            dimensions = item.get("dimensions", item.get("dimensions_detail"))
            if isinstance(dimensions, list):
                dimensions = dimensions[0] if dimensions else None
            
            # Create Painting object
            painting = Painting(
                id=f"yale_{item_id}",
                title=title,
                artist=artist,
                date=year,
                date_range=date_str,
                object_type=obj_type,
                medium=medium,
                dimensions=dimensions,
                description=description,
                image_url=image_url,
                provenance=provenance,
                source_museum=self.SOURCE,
                source_url=source_url,
                keywords=["painting"] if "painting" in obj_type.lower() else [],
                century=get_century(year) if year else None,
            )
            
            return painting
            
        except Exception as e:
            print(f"Error parsing Yale item: {e}")
            return None

    def _is_painting(self, obj_type: str, title: str) -> bool:
        """
        Check if object is a painting.
        
        Args:
            obj_type: Object type from API
            title: Artwork title
        
        Returns:
            True if likely a painting, False otherwise
        """
        painting_keywords = [
            "painting", "oil", "watercolor", "acrylic", "tempera",
            "canvas", "portrait", "landscape", "still life", "fresco", "gouache"
        ]
        
        type_lower = str(obj_type).lower()
        title_lower = str(title).lower()
        
        for keyword in painting_keywords:
            if keyword in type_lower or keyword in title_lower:
                return True
        
        return False

    def _get_provenance(self, item: dict) -> Provenance or None:
        """
        Extract provenance information from Yale item.
        
        Args:
            item: Raw item data from Yale
        
        Returns:
            Provenance object or None
        """
        try:
            provenance_data = Provenance(
                acquisition_date=item.get("acquisition_date"),
                former_owners=item.get("provenance", item.get("former_owners", [])),
                exhibition_history=item.get("exhibition_history", item.get("exhibitions", [])),
                legal_status=item.get("credit_line", item.get("rights_statement", "Unknown")),
            )
            
            # Only return if there's actual provenance data
            if any([
                provenance_data.acquisition_date,
                provenance_data.former_owners,
                provenance_data.exhibition_history
            ]):
                return provenance_data
            
            return None
            
        except Exception:
            return None

    def get_provenance(self, painting_id: str) -> dict or None:
        """
        Get detailed provenance information for a painting.
        
        Args:
            painting_id: ID of the painting from search results
        
        Returns:
            Provenance data or None
        """
        try:
            # Remove 'yale_' prefix if present
            if painting_id.startswith("yale_"):
                painting_id = painting_id[5:]
            
            # Fetch individual object details
            url = f"{self.BASE_URL}/v1/artworks/{painting_id}"
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            item = response.json().get("data", {})
            return self._get_provenance(item)
            
        except Exception as e:
            print(f"Error getting Yale provenance: {e}")
            return None
