"""
API Clients package for museum API integration
"""

from api_clients.base_client import BaseAPIClient
from api_clients.metropolitan_museum import MetropolitanMuseumClient
from api_clients.smithsonian import SmithsonianClient
from api_clients.art_institute_chicago import ArtInstituteChicagoClient
from api_clients.harvard_art_museums import HarvardArtMuseumsClient
from api_clients.yale_art_gallery import YaleArtGalleryClient
from api_clients.europeana import EuropeanaClient
from api_clients.dpla import DPLAClient
from api_clients.rijksmuseum import RijksmuseumClient
from api_clients.getty_research_institute import GettyResearchInstituteClient
from api_clients.museum_data_service import MuseumDataServiceClient
from api_clients.manager import APIClientManager

__all__ = [
    "BaseAPIClient",
    "MetropolitanMuseumClient",
    "SmithsonianClient",
    "ArtInstituteChicagoClient",
    "HarvardArtMuseumsClient",
    "YaleArtGalleryClient",
    "EuropeanaClient",
    "DPLAClient",
    "RijksmuseumClient",
    "GettyResearchInstituteClient",
    "MuseumDataServiceClient",
    "APIClientManager"
]
