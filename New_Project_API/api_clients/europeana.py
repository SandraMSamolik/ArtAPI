import requests
from models import Painting, Provenance
from utils import extract_year, is_19th_20th_century, get_century
from .base_client import BaseAPIClient


class EuropeanaClient(BaseAPIClient):
    """
    Search Europeana API for artworks and cultural artifacts.
    Europeana provides access to millions of items from European museums, libraries, archives, and galleries.
    Free API: https://api.europeana.eu/record/v2/search
    """

    BASE_URL = "https://api.europeana.eu/record/v2/search"
    # Free API key from: https://pro.europeana.eu/profile/apps
    # For demo purposes, using a free tier key - register your own at the link above
    API_KEY = "apidemo"  # Demo key - replace with your own for production
    SOURCE = "Europeana"

    def search(self, query, start_year=1800, end_year=1999, object_type="painting", limit=50):
        """
        Search Europeana for artworks matching the query.
        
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
                "wskey": self.API_KEY,
                "rows": limit,
                "profile": "rich",
                "qf": "TYPE:IMAGE",  # Only images
            }

            response = requests.get(self.BASE_URL, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()

            paintings = []
            if "items" in data:
                for item in data["items"][:limit]:
                    painting = self._parse_item(item, start_year, end_year, object_type)
                    if painting:
                        paintings.append(painting)

            return paintings

        except Exception as e:
            print(f"Error searching Europeana: {e}")
            return []

    def _parse_item(self, item, start_year, end_year, object_type):
        """
        Parse Europeana item into Painting object.
        
        Args:
            item: Raw Europeana item data
            start_year: Minimum year filter
            end_year: Maximum year filter
            object_type: Type filter
        
        Returns:
            Painting object or None if doesn't match criteria
        """
        try:
            # Extract basic info
            item_id = item.get("id", "")
            title = item.get("title", ["Unknown"])[0] if isinstance(item.get("title"), list) else item.get("title", "Unknown")
            
            # Get artist
            creator = item.get("dcCreator", [])
            artist = creator[0] if creator else "Unknown"

            # Get date
            date_field = item.get("year", item.get("dctermsIssued", [None]))[0] if isinstance(item.get("dctermsIssued"), list) else None
            if not date_field:
                date_field = item.get("year")
            date_str = str(date_field) if date_field else ""
            year = extract_year(date_str) if date_str else None

            # Filter by date range
            if not year or year < start_year or year > end_year:
                return None

            # Get medium/type
            object_types = item.get("type", [])
            if object_types and isinstance(object_types, list):
                obj_type = object_types[0]
            else:
                obj_type = str(object_types) if object_types else "artwork"

            # Check if it's a painting
            if not self._is_painting(obj_type, title):
                return None

            # Get image URL
            image_url = ""
            if "edmPreview" in item:
                image_url = item["edmPreview"][0] if isinstance(item["edmPreview"], list) else item["edmPreview"]

            # Get description
            description = ""
            if "dcDescription" in item:
                desc_list = item["dcDescription"]
                description = desc_list[0] if isinstance(desc_list, list) and desc_list else ""

            # Get source URL
            source_url = f"https://www.europeana.eu/en/item{item_id}"

            # Get provenance data
            provenance = self._get_provenance(item)

            # Create Painting object
            painting = Painting(
                id=item_id,
                title=title,
                artist=artist,
                date=date_str,
                date_range=None,
                object_type=obj_type,
                medium=item.get("dcType", ["Unknown"])[0] if isinstance(item.get("dcType"), list) else "Unknown",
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
            print(f"Error parsing Europeana item: {e}")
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
            item: Raw item data from Europeana
        
        Returns:
            Provenance object or None
        """
        try:
            provenance_data = Provenance(
                acquisition_date=item.get("year"),
                former_owners=item.get("dcProvenanceStatement", []),
                exhibition_history=item.get("dcRelation", []),
                legal_status=item.get("rights", ["Unknown"])[0] if isinstance(item.get("rights"), list) else item.get("rights"),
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
            params = {"wskey": self.API_KEY, "profile": "rich"}
            url = f"https://api.europeana.eu/record/v2{painting_id}.json"
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()

            if "object" in data:
                return self._get_provenance(data["object"])
            return None

        except Exception as e:
            print(f"Error getting Europeana provenance: {e}")
            return None
