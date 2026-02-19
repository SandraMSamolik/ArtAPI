import re
from typing import Optional, Tuple
from datetime import datetime


def extract_year(date_string: Optional[str]) -> Optional[int]:
    """Extract year from various date formats. Returns first year found."""
    if not date_string:
        return None
    
    # Try to find 4-digit year
    match = re.search(r'\b(1[0-9]{3}|2[0-9]{3})\b', str(date_string))
    if match:
        return int(match.group(1))
    return None


def artist_name_matches(artist: str, query: str) -> bool:
    """Check if artist name matches search query"""
    if not artist or not query:
        return False
    
    # Normalize by removing punctuation
    import re
    artist_norm = re.sub(r'[^a-z0-9\s]', '', artist.lower())
    query_norm = re.sub(r'[^a-z0-9\s]', '', query.lower())

    # Split into meaningful parts (ignore 1-letter parts)
    qparts = [p for p in query_norm.split() if len(p) > 1]
    if not qparts:
        return False

    # If any query part is contained in artist name, accept
    for part in qparts:
        if part in artist_norm:
            return True

    # Also allow matching on last name if query is full name reversed/partial
    # e.g., search 'seurat' should match 'georges seurat' or 'Seurat, Georges'
    last = qparts[-1]
    if last in artist_norm:
        return True

    return False


def is_19th_20th_century(year: Optional[int]) -> bool:
    """Check if year is in 19th or 20th century (1800-1999)"""
    if not year:
        return False
    return 1800 <= year <= 1999


def get_century(year: Optional[int]) -> Optional[int]:
    """Get century number from year (19 or 20)"""
    if not year:
        return None
    if 1800 <= year <= 1899:
        return 19
    elif 1900 <= year <= 1999:
        return 20
    return None


def parse_date_range(date_string: Optional[str]) -> Tuple[Optional[int], Optional[int]]:
    """Parse date range like '1850-1870' or '1850' into (start, end)"""
    if not date_string:
        return (None, None)
    
    date_str = str(date_string).strip()
    
    # Handle ranges like "1850-1870"
    if '-' in date_str:
        parts = date_str.split('-')
        if len(parts) == 2:
            start = extract_year(parts[0])
            end = extract_year(parts[1])
            return (start, end)
    
    # Single year
    year = extract_year(date_str)
    return (year, year)


def normalize_object_type(obj_type: Optional[str]) -> Optional[str]:
    """Normalize object type strings to standardized format"""
    if not obj_type:
        return None
    
    obj_type_lower = obj_type.lower().strip()
    
    # Map common variations to standard names
    painting_keywords = ['painting', 'oil', 'watercolor', 'acrylic', 'tempera', 'fresco']
    print_keywords = ['print', 'etching', 'engraving', 'lithograph', 'woodcut']
    
    if any(keyword in obj_type_lower for keyword in painting_keywords):
        return 'painting'
    elif any(keyword in obj_type_lower for keyword in print_keywords):
        return 'print'
    
    return obj_type_lower


def filter_by_provenance(provenance) -> bool:
    """Check if provenance data is substantial (not empty)"""
    if not provenance:
        return False
    
    return (
        provenance.acquisition_date or
        provenance.former_owners or
        provenance.exhibition_history or
        provenance.conservation_notes or
        provenance.legal_status
    )
