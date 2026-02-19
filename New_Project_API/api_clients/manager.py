"""
API Client Manager - Aggregates searches across all museum APIs
"""

from typing import List, Optional
from models import Painting, SearchResults
from api_clients.metropolitan_museum import MetropolitanMuseumClient
from api_clients.smithsonian import SmithsonianClient
from api_clients.art_institute_chicago import ArtInstituteChicagoClient
from api_clients.harvard_art_museums import HarvardArtMuseumsClient
from api_clients.yale_art_gallery import YaleArtGalleryClient
from api_clients.museum_data_service import MuseumDataServiceClient
from api_clients.getty_research_institute import GettyResearchInstituteClient
import time


class APIClientManager:
    """Manages all API clients and aggregates search results"""
    
    def __init__(self, enable_all: bool = True, mds_token: str = None, harvard_api_key: str = None, getty_api_url: str = None, getty_api_key: str = None, smithsonian_api_key: str = None):
        """Initialize all API clients
        
        Args:
            enable_all: Whether to enable all clients
            mds_token: Museum Data Service API token (optional)
                      Get one at: https://museumdata.uk/object-search/
            harvard_api_key: Harvard Art Museums API key (optional)
                           Request at: https://docs.google.com/forms/d/1Fe1H4nOhFkrLpaeBpLAnSrIMYvcAxnYWm0IU9a6IkFA/
        """
        self.clients = {}
        
        # Initialize implemented clients - only those that work
        self.clients['metropolitan'] = MetropolitanMuseumClient()
        self.clients['smithsonian'] = SmithsonianClient(api_key=smithsonian_api_key)
        self.clients['artic'] = ArtInstituteChicagoClient()
        self.clients['yale'] = YaleArtGalleryClient()  # Free, no API key needed
        
        # Museum Data Service - requires API token (optional)
        if mds_token:
            self.clients['mds'] = MuseumDataServiceClient(api_token=mds_token)

        # Getty Research Institute - optional. Provide a search endpoint URL to enable.
        if getty_api_url:
            self.clients['getty'] = GettyResearchInstituteClient(api_base_url=getty_api_url, api_key=getty_api_key)
        
        # Harvard Art Museums - requires API key (optional)
        # Get unlimited access with a free API key from:
        # https://docs.google.com/forms/d/1Fe1H4nOhFkrLpaeBpLAnSrIMYvcAxnYWm0IU9a6IkFA/
        if harvard_api_key:
            self.clients['harvard'] = HarvardArtMuseumsClient(api_key=harvard_api_key)
        
        # Museum Data Service - requires API token (optional)
        if mds_token:
            self.clients['mds'] = MuseumDataServiceClient(api_token=mds_token)
        
        # The following require API keys or have non-functional free endpoints:
        # self.clients['europeana'] = EuropeanaClient()  # 404 on endpoint
        # self.clients['dpla'] = DPLAClient()  # 403 Forbidden - requires valid API key
        # self.clients['rijksmuseum'] = RijksmuseumClient()  # 404 on endpoint
        # self.clients['harvard'] = HarvardArtMuseumsClient()  # Requires paid API key
    
    def search(
        self,
        query: str,
        start_year: int = 1800,
        end_year: int = 1999,
        object_type: str = "painting",
        focus_on_provenance: bool = True,
        search_all_apis: bool = True,
        specific_apis: Optional[List[str]] = None
    ) -> SearchResults:
        """
        Search across multiple APIs
        
        Args:
            query: Search query string
            start_year: Filter start year (default 1800)
            end_year: Filter end year (default 1999)
            object_type: Object type to filter (default "painting")
            focus_on_provenance: Prioritize results with provenance data
            search_all_apis: Search all available APIs
            specific_apis: List of specific APIs to search (if not searching all)
        
        Returns:
            SearchResults with aggregated results
        """
        start_time = time.time()
        
        # Determine which APIs to search
        apis_to_search = specific_apis if specific_apis and not search_all_apis else self.clients.keys()
        
        all_paintings = []
        searched_apis = []
        
        # Search each API
        for api_name in apis_to_search:
            if api_name not in self.clients:
                print(f"API '{api_name}' not found")
                continue
            
            try:
                print(f"Searching {api_name}...")
                client = self.clients[api_name]
                
                # Get paintings from this API
                paintings = client.search(query)
                
                # Filter paintings with artist name matching
                filtered_paintings = client.filter_paintings(
                    paintings,
                    start_year=start_year,
                    end_year=end_year,
                    object_type=object_type,
                    artist_query=query
                )
                
                all_paintings.extend(filtered_paintings)
                searched_apis.append(api_name)
                
            except Exception as e:
                print(f"Error searching {api_name}: {e}")
        
        # Sort results
        if focus_on_provenance:
            # Sort by provenance availability, then by date (most recent first)
            all_paintings.sort(
                key=lambda x: (
                    x.provenance is not None,
                    x.date or 0
                ),
                reverse=True
            )
        else:
            # Sort by date (most recent first)
            all_paintings.sort(key=lambda x: x.date or 0, reverse=True)
        
        # Remove duplicates based on title and artist
        unique_paintings = self._remove_duplicates(all_paintings)
        
        duration = time.time() - start_time
        
        # Create search results
        results = SearchResults(
            query=query,
            total_results=len(all_paintings),
            results=unique_paintings,
            search_duration=duration,
            apis_searched=searched_apis,
            filtered_count=len(unique_paintings)
        )
        
        return results
    
    def _remove_duplicates(self, paintings: List[Painting]) -> List[Painting]:
        """Remove duplicate paintings based on title and artist"""
        seen = set()
        unique = []
        
        for painting in paintings:
            # Normalize for comparison
            title = painting.title.lower().strip()
            artist = painting.artist.lower().strip()
            year = painting.date or 0
            
            key = (title, artist, year)
            if key not in seen:
                seen.add(key)
                unique.append(painting)
        
        return unique
    
    def get_provenance_details(self, painting_id: str) -> Optional[dict]:
        """Get detailed provenance information for a painting"""
        # Extract API name from ID
        if '_' in painting_id:
            api_name = painting_id.split('_')[0]
            if api_name in self.clients:
                return self.clients[api_name].get_provenance(painting_id)
        
        return None
    
    def close_all(self):
        """Close all API client sessions"""
        for client in self.clients.values():
            client.close()
