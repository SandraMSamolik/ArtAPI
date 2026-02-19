"""
Metropolitan Museum of Art API Client
No authentication required
API: https://collectionapi.metmuseum.org/public/collection/v1
"""

from typing import List, Optional, Dict, Any
from models import Painting, Provenance
from api_clients.base_client import BaseAPIClient
from utils import extract_year, get_century
import requests


class MetropolitanMuseumClient(BaseAPIClient):
    """Client for Metropolitan Museum of Art API"""
    
    BASE_URL = "https://collectionapi.metmuseum.org/public/collection/v1"
    
    def __init__(self):
        super().__init__(timeout=10)
        self.museum_name = "Metropolitan Museum of Art"
        # Maximum number of object IDs to fetch from the Met search endpoint.
        # Increased from 30 to a higher default to surface more matches for artists
        # like Monet. Adjust if you experience rate limiting.
        self.MAX_SEARCH_RESULTS = 50
    
    def search(self, query: str, **kwargs) -> List[Painting]:
        """Search the Met collection"""
        try:
            # Search endpoint
            search_url = f"{self.BASE_URL}/search"
            params = {
                "q": query,
                "isOnView": False,
                "isHighlight": False
            }
            
            response = self.session.get(search_url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            object_ids = data.get("objectIDs", [])[: self.MAX_SEARCH_RESULTS]
            
            paintings = []
            for obj_id in object_ids:
                painting = self._get_object_details(obj_id)
                if painting:
                    paintings.append(painting)
            
            return paintings
            
        except Exception as e:
            print(f"Error searching Met Museum: {e}")
            return []
    
    def _get_object_details(self, object_id: int) -> Optional[Painting]:
        """Get details for a specific object"""
        try:
            url = f"{self.BASE_URL}/objects/{object_id}"
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            obj = response.json()
            
            # Check if it's a painting
            if not self._is_painting(obj):
                return None
            
            # Extract date
            date_display = obj.get("objectDate", "")
            year = extract_year(date_display)
            
            # Skip if no date
            if not year and not date_display:
                return None
            
            # Extract provenance
            provenance = self._extract_provenance(obj)
            
            # Create Painting object
            painting = Painting(
                id=f"met_{object_id}",
                title=obj.get("title", "Unknown"),
                artist=self._get_artist_name(obj),
                date=year,
                date_range=date_display,
                object_type=obj.get("objectName", "painting"),
                medium=obj.get("medium", None),
                dimensions=obj.get("dimensions", None),
                description=obj.get("objectURL", None),
                image_url=obj.get("primaryImage", None),
                provenance=provenance,
                source_museum=self.museum_name,
                source_url=obj.get("objectURL", ""),
                century=get_century(year)
            )
            
            return painting
            
        except Exception as e:
            # Silently skip on error (e.g., 403 Forbidden)
            return None
    
    def _is_painting(self, obj: Dict[str, Any]) -> bool:
        """Check if object is a painting"""
        object_name = obj.get("objectName", "").lower()
        object_type = obj.get("classification", "").lower()
        medium = obj.get("medium", "").lower()
        
        painting_keywords = ["painting", "oil", "watercolor", "acrylic", "tempera", "fresco", "canvas"]
        return any(keyword in object_name or keyword in object_type or keyword in medium for keyword in painting_keywords)
    
    def _get_artist_name(self, obj: Dict[str, Any]) -> str:
        """Extract artist name from object"""
        # Try primary artist display name first
        if obj.get("artistDisplayName"):
            artist = obj.get("artistDisplayName").strip()
            if artist and artist != "Unknown":
                return artist
        
        # Try artist name if available
        if obj.get("artistName"):
            return obj.get("artistName").strip()
        
        # Try artist prefix
        if obj.get("artistPrefix"):
            return obj.get("artistPrefix").strip()
        
        return "Unknown"
    
    def _extract_provenance(self, obj: Dict[str, Any]) -> Optional[Provenance]:
        """Extract provenance information from Met object"""
        provenance_text = obj.get("provenance", "")
        exhibition_text = obj.get("exhHistory", "")
        
        if provenance_text or exhibition_text:
            return Provenance(
                source_url=obj.get("objectURL", ""),
                raw_data={
                    "provenance": provenance_text,
                    "exhibition_history": exhibition_text,
                    "credit_line": obj.get("creditLine", "")
                }
            )
        
        return None
    
    def get_provenance(self, object_id: str) -> Optional[Dict[str, Any]]:
        """Get provenance for a specific object"""
        try:
            # Remove 'met_' prefix if present
            if object_id.startswith("met_"):
                object_id = object_id[4:]
            
            url = f"{self.BASE_URL}/objects/{object_id}"
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            obj = response.json()
            return {
                "provenance": obj.get("provenance", ""),
                "exhibition_history": obj.get("exhHistory", ""),
                "credit_line": obj.get("creditLine", "")
            }
            
        except Exception as e:
            print(f"Error getting provenance from Met: {e}")
            return None
