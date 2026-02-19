"""
Art Institute of Chicago API Client
No authentication required
API: https://api.artic.edu/api/v1
"""

from typing import List, Optional, Dict, Any
from models import Painting, Provenance
from api_clients.base_client import BaseAPIClient
from utils import extract_year, get_century
import requests


class ArtInstituteChicagoClient(BaseAPIClient):
    """Client for Art Institute of Chicago API"""
    
    BASE_URL = "https://api.artic.edu/api/v1"
    
    def __init__(self):
        super().__init__(timeout=10)
        self.museum_name = "Art Institute of Chicago"
    
    def search(self, query: str, **kwargs) -> List[Painting]:
        """Search Art Institute of Chicago collections"""
        try:
            search_url = f"{self.BASE_URL}/artworks/search"
            
            params = {
                "q": query,
                "limit": 50,
                "fields": "id,title,artist_title,date_display,image_id,material_titles,artwork_type_title,provenance_text"
            }
            
            response = self.session.get(search_url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            results = data.get("data", [])
            
            paintings = []
            for result in results:
                painting = self._build_painting(result)
                if painting:
                    paintings.append(painting)
            
            return paintings
            
        except Exception as e:
            print(f"Error searching Art Institute of Chicago: {e}")
            return []
    
    def _build_painting(self, result: Dict[str, Any]) -> Optional[Painting]:
        """Build Painting object from Art Institute result"""
        try:
            title = result.get("title", "Unknown")
            artwork_type = result.get("artwork_type_title", "painting")
            
            if not self._is_painting_type(artwork_type):
                return None
            
            date_display = result.get("date_display", "")
            year = extract_year(date_display)
            
            image_url = None
            image_id = result.get("image_id")
            if image_id:
                image_url = f"https://www.artic.edu/iiif/2/{image_id}/full/400,/0/default.jpg"
            
            provenance = self._extract_provenance(result)
            
            painting = Painting(
                id=f"artic_{result.get('id', '')}",
                title=title,
                artist=result.get("artist_title", "Unknown"),
                date=year,
                date_range=date_display,
                object_type=artwork_type,
                medium=self._get_materials(result),
                dimensions=result.get("dimensions", None),
                description=result.get("description", None),
                image_url=image_url,
                provenance=provenance,
                source_museum=self.museum_name,
                source_url=f"https://www.artic.edu/artworks/{result.get('id', '')}",
                century=get_century(year)
            )
            
            return painting
            
        except Exception as e:
            print(f"Error building painting from ARTIC: {e}")
            return None
    
    def _is_painting_type(self, artwork_type: str) -> bool:
        """Check if artwork type is a painting"""
        if not artwork_type:
            return False
        
        artwork_type_lower = artwork_type.lower()
        painting_keywords = ["painting", "oil", "watercolor", "acrylic", "tempera", "fresco", "portrait", "landscape"]
        
        return any(keyword in artwork_type_lower for keyword in painting_keywords)
    
    def _get_materials(self, result: Dict[str, Any]) -> Optional[str]:
        """Extract materials/medium from result"""
        materials = result.get("material_titles", [])
        if materials:
            if isinstance(materials, list):
                return ", ".join(materials)
            return materials
        return None
    
    def _extract_provenance(self, result: Dict[str, Any]) -> Optional[Provenance]:
        """Extract provenance from Art Institute result"""
        provenance_text = result.get("provenance_text", "")
        
        if provenance_text:
            return Provenance(
                source_url=f"https://www.artic.edu/artworks/{result.get('id', '')}",
                raw_data={
                    "provenance": provenance_text
                }
            )
        
        return None
    
    def get_provenance(self, object_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed provenance for a specific object"""
        try:
            if object_id.startswith("artic_"):
                object_id = object_id[6:]
            
            url = f"{self.BASE_URL}/artworks/{object_id}"
            params = {
                "fields": "provenance_text,exhibition_history,credit_line"
            }
            
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            artwork = data.get("data", {})
            
            return {
                "provenance": artwork.get("provenance_text", ""),
                "exhibition_history": artwork.get("exhibition_history", ""),
                "credit_line": artwork.get("credit_line", "")
            }
            
        except Exception as e:
            print(f"Error getting provenance from ARTIC: {e}")
            return None
