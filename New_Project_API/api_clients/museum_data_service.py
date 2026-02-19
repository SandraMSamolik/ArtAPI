import requests
from models import Painting, Provenance
from utils import extract_year, artist_name_matches, get_century
from .base_client import BaseAPIClient


class MuseumDataServiceClient(BaseAPIClient):
    """
    Search Museum Data Service (MDS) API for UK museum artifacts.
    MDS aggregates data from 180+ UK Accredited museums with 6.6M+ object records.
    Free API with token: https://museumdata.uk/object-search/
    API Docs: https://mds-data-2.ciim.k-int.com/api/swagger-ui/index.html
    """

    BASE_URL = "https://mds-data-2.ciim.k-int.com/api/v1"
    SOURCE = "Museum Data Service"
    
    def __init__(self, api_token: str = None):
        """
        Initialize MDS client.
        
        Args:
            api_token: API token from https://museumdata.uk/object-search/
                      Request a token by filling the form and selecting "Get API token"
        """
        super().__init__(timeout=10)
        self.api_token = api_token or ""
        self.headers = {
            "Authorization": f"Bearer {self.api_token}" if api_token else "",
            "Accept": "application/json"
        }

    def search(self, query: str, **kwargs) -> list:
        """
        Search MDS for paintings/artworks.
        
        Args:
            query: Search term
            **kwargs: Additional parameters (start_year, end_year, etc.)
        
        Returns:
            List of Painting objects
        """
        if not self.api_token:
            print("Warning: MDS API token not configured. Get one at https://museumdata.uk/object-search/")
            return []
        
        try:
            # Search endpoint for objects
            search_url = f"{self.BASE_URL}/search-results"
            params = {
                "q": query,
                "type": "object",
                "page_size": 50,
                "page": 0,
            }
            
            response = self.session.get(
                search_url,
                params=params,
                headers=self.headers,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            data = response.json()
            paintings = []
            
            # Parse results - MDS returns object records
            if "hits" in data and "hits" in data["hits"]:
                for item in data["hits"]["hits"][:50]:
                    source = item.get("_source", {})
                    painting = self._parse_item(source)
                    if painting:
                        paintings.append(painting)
            
            return paintings
            
        except Exception as e:
            print(f"Error searching MDS: {e}")
            return []

    def _parse_item(self, item: dict) -> Painting or None:
        """
        Parse MDS object record into Painting object.
        
        Args:
            item: Raw MDS item data
        
        Returns:
            Painting object or None if doesn't match criteria
        """
        try:
            # Extract basic fields
            item_id = item.get("_id", item.get("id", ""))
            title = item.get("title", "Unknown")
            
            # Get artist/creator
            creator = item.get("creator", item.get("actors", []))
            if isinstance(creator, list):
                artist = creator[0] if creator else "Unknown"
            else:
                artist = creator if creator else "Unknown"
            
            # Extract date
            date_field = item.get("date", item.get("production_date", ""))
            if isinstance(date_field, list):
                date_field = date_field[0] if date_field else ""
            
            date_str = str(date_field) if date_field else ""
            year = extract_year(date_str) if date_str else None
            
            # Skip if no date
            if not year:
                return None
            
            # Get object type
            obj_type = item.get("type_of_object", item.get("object_type", "artwork"))
            if isinstance(obj_type, list):
                obj_type = obj_type[0] if obj_type else "artwork"
            
            # Check if it's a painting
            if not self._is_painting(obj_type, title):
                return None
            
            # Get image URL
            image_url = ""
            if "thumbnail_url" in item:
                image_url = item["thumbnail_url"]
            elif "image_url" in item:
                image_url = item["image_url"]
            
            # Get description
            description = item.get("description", item.get("summary", ""))
            if isinstance(description, list):
                description = description[0] if description else ""
            
            # Get source URL
            source_url = item.get("url", f"https://museumdata.uk/object/{item_id}")
            
            # Get provenance data
            provenance = self._get_provenance(item)
            
            # Get medium/materials
            medium = "Unknown"
            if "materials" in item:
                mat = item["materials"]
                medium = mat[0] if isinstance(mat, list) and mat else str(mat)
            elif "medium" in item:
                medium = item["medium"]
            
            # Get dimensions
            dimensions = item.get("dimensions", None)
            if isinstance(dimensions, list):
                dimensions = dimensions[0] if dimensions else None
            
            # Create Painting object
            painting = Painting(
                id=f"mds_{item_id}",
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
            print(f"Error parsing MDS item: {e}")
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
            "canvas", "portrait", "landscape", "still life", "fresco"
        ]
        
        type_lower = str(obj_type).lower()
        title_lower = str(title).lower()
        
        for keyword in painting_keywords:
            if keyword in type_lower or keyword in title_lower:
                return True
        
        return False

    def _get_provenance(self, item: dict) -> Provenance or None:
        """
        Extract provenance information from MDS item.
        
        Args:
            item: Raw item data from MDS
        
        Returns:
            Provenance object or None
        """
        try:
            provenance_data = Provenance(
                acquisition_date=item.get("acquisition_date", item.get("date_acquired")),
                former_owners=item.get("provenance", item.get("previous_owners", [])),
                exhibition_history=item.get("exhibition_history", item.get("exhibitions", [])),
                legal_status=item.get("legal_status", item.get("credit_line", "Unknown")),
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
        if not self.api_token:
            return None
        
        try:
            # Remove 'mds_' prefix if present
            if painting_id.startswith("mds_"):
                painting_id = painting_id[4:]
            
            # Fetch individual object details
            url = f"{self.BASE_URL}/objects/{painting_id}"
            response = self.session.get(
                url,
                headers=self.headers,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            item = response.json().get("_source", {})
            return self._get_provenance(item)
            
        except Exception as e:
            print(f"Error getting MDS provenance: {e}")
            return None
