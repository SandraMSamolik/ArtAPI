"""
Harvard Art Museums API Client
No authentication required for basic searches
API: https://api.harvardartmuseums.org/
"""

from typing import List, Optional, Dict, Any
from models import Painting, Provenance
from api_clients.base_client import BaseAPIClient
from utils import extract_year, get_century
import requests


class HarvardArtMuseumsClient(BaseAPIClient):
    """Client for Harvard Art Museums API"""
    
    BASE_URL = "https://api.harvardartmuseums.org"
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__(timeout=10)
        self.museum_name = "Harvard Art Museums"
        self.api_key = api_key or "test"
    
    def search(self, query: str, **kwargs) -> List[Painting]:
        """Search Harvard Art Museums collections"""
        try:
            search_url = f"{self.BASE_URL}/object"
            
            params = {
                "apikey": self.api_key,
                "q": query,
                "size": 50,
                "fields": "id,title,dated,people,objecttype,medium,provenance,url,images"
            }
            
            response = self.session.get(search_url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            results = data.get("records", [])
            
            paintings = []
            for result in results:
                painting = self._build_painting(result)
                if painting:
                    paintings.append(painting)
            
            return paintings
            
        except Exception as e:
            print(f"Error searching Harvard Art Museums: {e}")
            return []
    
    def _build_painting(self, result: Dict[str, Any]) -> Optional[Painting]:
        """Build Painting object from Harvard result"""
        try:
            title = result.get("title", "Unknown")
            object_type = result.get("objecttype", "painting")
            
            if not self._is_painting_type(object_type):
                return None
            
            dated = result.get("dated", "")
            year = extract_year(dated)
            
            image_url = None
            images = result.get("images", [])
            if images and len(images) > 0:
                image_url = images[0].get("iiifbaseuri", "")
            
            provenance = self._extract_provenance(result)
            artist = self._get_artist(result)
            
            painting = Painting(
                id=f"harvard_{result.get('id', '')}",
                title=title,
                artist=artist,
                date=year,
                date_range=dated,
                object_type=object_type,
                medium=result.get("medium", None),
                dimensions=result.get("dimensions", None),
                description=result.get("description", None),
                image_url=image_url,
                provenance=provenance,
                source_museum=self.museum_name,
                source_url=result.get("url", ""),
                century=get_century(year)
            )
            
            return painting
            
        except Exception as e:
            print(f"Error building painting from Harvard: {e}")
            return None
    
    def _is_painting_type(self, object_type: str) -> bool:
        """Check if object type is a painting"""
        if not object_type:
            return False
        
        object_type_lower = object_type.lower()
        painting_keywords = ["painting", "oil", "watercolor", "acrylic", "tempera", "fresco", "portrait", "landscape"]
        
        return any(keyword in object_type_lower for keyword in painting_keywords)
    
    def _get_artist(self, result: Dict[str, Any]) -> str:
        """Extract artist name from people array"""
        people = result.get("people", [])
        if people and len(people) > 0:
            person = people[0]
            if isinstance(person, dict):
                return person.get("name", "Unknown")
            else:
                return str(person)
        return "Unknown"
    
    def _extract_provenance(self, result: Dict[str, Any]) -> Optional[Provenance]:
        """Extract provenance from Harvard result"""
        provenance_text = result.get("provenance", "")
        
        if provenance_text:
            return Provenance(
                source_url=result.get("url", ""),
                raw_data={
                    "provenance": provenance_text
                }
            )
        
        return None
    
    def get_provenance(self, object_id: str) -> Optional[Dict[str, Any]]:
        """Get provenance for a specific object"""
        try:
            if object_id.startswith("harvard_"):
                object_id = object_id[8:]
            
            url = f"{self.BASE_URL}/object/{object_id}"
            params = {
                "apikey": self.api_key,
                "fields": "provenance,creditline"
            }
            
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            record = data.get("record", {})
            
            return {
                "provenance": record.get("provenance", ""),
                "credit_line": record.get("creditline", "")
            }
            
        except Exception as e:
            print(f"Error getting provenance from Harvard: {e}")
            return None
