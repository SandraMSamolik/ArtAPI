"""
FastAPI Web Application for Museum API Aggregation
Search paintings from multiple museums with focus on 19th-20th century works and provenance
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from typing import Optional, List
from models import SearchQuery, SearchResults
from api_clients.manager import APIClientManager
import uvicorn

# Initialize FastAPI app
app = FastAPI(
    title="Artifact & Painting Search API",
    description="Search across multiple museum APIs for paintings with focus on provenance data",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize API Manager
# To add Museum Data Service, pass your API token:
# 1. Visit https://museumdata.uk/object-search/
# 2. Click "Get an API token" at the bottom
# 3. Fill the form and receive your token
# Then uncomment and set MDS_TOKEN below:
# mds_token = "your_token_here"
# api_manager = APIClientManager(mds_token=mds_token)

# If you have a Smithsonian API key, set it here (recommended instead of DEMO_KEY)
# You can request a key from: https://api.si.edu/
# smithsonian_api_key = "your_real_key"
smithsonian_api_key = None

api_manager = APIClientManager(
    mds_token=None,
    harvard_api_key="b9d4f8ec-8ca6-4845-b915-e5e758892771",
    getty_api_url=None,
    getty_api_key=None,
    smithsonian_api_key=smithsonian_api_key
)


@app.on_event("shutdown")
async def shutdown_event():
    """Close all API connections on shutdown"""
    api_manager.close_all()


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the web interface"""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Painting Search - Museum APIs</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }
            
            body {
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 20px;
            }
            
            .container {
                max-width: 1200px;
                margin: 0 auto;
                background: white;
                border-radius: 10px;
                box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
                overflow: hidden;
            }
            
            .header {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 40px;
                text-align: center;
            }
            
            .header h1 {
                font-size: 2.5em;
                margin-bottom: 10px;
            }
            
            .header p {
                font-size: 1.1em;
                opacity: 0.9;
            }
            
            .content {
                padding: 40px;
            }
            
            .search-section {
                background: #f8f9fa;
                padding: 30px;
                border-radius: 8px;
                margin-bottom: 30px;
            }
            .apis-panel {
                background: #fff7e6;
                border: 1px solid #ffe8b3;
                padding: 16px 20px;
                border-radius: 6px;
                margin-bottom: 18px;
                color: #5a4a1a;
            }
            .apis-panel h3 {
                margin-bottom: 8px;
                font-size: 1.05em;
            }
            .apis-list {
                display: flex;
                gap: 10px;
                flex-wrap: wrap;
                margin-top: 8px;
            }
            .apis-item {
                background: #fff3d6;
                padding: 6px 10px;
                border-radius: 4px;
                font-weight: 600;
                font-size: 0.9em;
                color: #6b4b00;
            }
            
            .form-group {
                margin-bottom: 20px;
            }
            
            label {
                display: block;
                font-weight: 600;
                margin-bottom: 8px;
                color: #333;
            }
            
            input[type="text"],
            input[type="number"],
            select {
                width: 100%;
                padding: 12px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 1em;
                font-family: inherit;
            }
            
            input[type="text"]:focus,
            input[type="number"]:focus,
            select:focus {
                outline: none;
                border-color: #667eea;
                box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
            }
            
            .form-row {
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 20px;
            }
            
            .checkbox-group {
                display: flex;
                align-items: center;
                gap: 10px;
            }
            
            input[type="checkbox"] {
                width: auto;
                cursor: pointer;
            }
            
            .button-group {
                display: flex;
                gap: 10px;
                margin-top: 30px;
            }
            
            button {
                padding: 12px 30px;
                border: none;
                border-radius: 4px;
                font-size: 1em;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.3s ease;
            }
            
            .btn-search {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                flex: 1;
            }
            
            .btn-search:hover {
                transform: translateY(-2px);
                box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
            }
            
            .btn-clear {
                background: #e0e0e0;
                color: #333;
            }
            
            .btn-clear:hover {
                background: #d0d0d0;
            }
            
            .results-section {
                margin-top: 40px;
            }
            
            .results-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 20px;
                padding-bottom: 15px;
                border-bottom: 2px solid #667eea;
            }
            
            .results-header h2 {
                font-size: 1.8em;
                color: #333;
            }
            
            .results-info {
                color: #666;
                font-size: 0.9em;
            }
            
            .painting-grid {
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
                gap: 25px;
                margin-top: 20px;
            }
            
            .painting-card {
                background: white;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                overflow: hidden;
                transition: all 0.3s ease;
                box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
            }
            
            .painting-card:hover {
                transform: translateY(-5px);
                box-shadow: 0 8px 20px rgba(0, 0, 0, 0.2);
            }
            
            .painting-image {
                width: 100%;
                height: 250px;
                background: #f0f0f0;
                overflow: hidden;
                display: flex;
                align-items: center;
                justify-content: center;
            }
            
            .painting-image img {
                width: 100%;
                height: 100%;
                object-fit: cover;
            }
            
            .painting-info {
                padding: 20px;
            }
            
            .painting-title {
                font-weight: 700;
                font-size: 1.1em;
                color: #333;
                margin-bottom: 8px;
                line-height: 1.4;
            }
            
            .painting-artist {
                color: #667eea;
                font-weight: 600;
                margin-bottom: 8px;
            }
            
            .painting-date {
                color: #999;
                font-size: 0.9em;
                margin-bottom: 12px;
            }
            
            .painting-museum {
                background: #f0f0f0;
                color: #666;
                padding: 6px 12px;
                border-radius: 4px;
                font-size: 0.85em;
                display: inline-block;
                margin-bottom: 12px;
            }
            
            .painting-provenance {
                background: #fffacd;
                border-left: 4px solid #ffd700;
                padding: 10px 12px;
                margin-top: 12px;
                border-radius: 4px;
                font-size: 0.85em;
                color: #555;
            }
            
            .painting-link {
                display: inline-block;
                color: #667eea;
                text-decoration: none;
                font-weight: 600;
                margin-top: 12px;
                transition: color 0.2s;
            }
            
            .painting-link:hover {
                color: #764ba2;
                text-decoration: underline;
            }
            
            .no-results {
                text-align: center;
                padding: 40px;
                color: #999;
                font-size: 1.1em;
            }
            
            .loading {
                text-align: center;
                padding: 40px;
                color: #667eea;
                font-size: 1.1em;
            }
            
            .spinner {
                border: 4px solid #f3f3f3;
                border-top: 4px solid #667eea;
                border-radius: 50%;
                width: 40px;
                height: 40px;
                animation: spin 1s linear infinite;
                margin: 0 auto 20px;
            }
            
            @keyframes spin {
                0% { transform: rotate(0deg); }
                100% { transform: rotate(360deg); }
            }
            
            .error {
                background: #fee;
                color: #c33;
                padding: 20px;
                border-radius: 4px;
                margin: 20px 0;
                border: 1px solid #fcc;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🎨 Painting & Artifact Search</h1>
                <p>Discover artworks across multiple major museums worldwide</p>
            </div>
            
            <div class="content">
                <div class="apis-panel" id="apisPanel">
                    <h3>Active APIs</h3>
                    <div id="activeApis">Loading active APIs...</div>
                    <div style="margin-top:8px; font-size:0.9em; opacity:0.9;">To enable Harvard or MDS add keys in the server config and restart.</div>
                </div>

                <div class="search-section">
                    <form id="searchForm" onsubmit="handleSearch(event)">
                        <div class="form-group">
                            <label for="query">Search Query *</label>
                            <input type="text" id="query" name="query" placeholder="e.g., portrait, landscape, Monet..." required>
                        </div>
                        
                        <div class="form-row">
                            <div class="form-group">
                                <label for="start_year">Start Year</label>
                                <input type="number" id="start_year" name="start_year" value="1800" min="1800" max="1999">
                            </div>
                            <div class="form-group">
                                <label for="end_year">End Year</label>
                                <input type="number" id="end_year" name="end_year" value="1999" min="1800" max="1999">
                            </div>
                        </div>
                        
                        <div class="button-group">
                            <button type="submit" class="btn-search">🔍 Search</button>
                            <button type="reset" class="btn-clear">Clear</button>
                        </div>
                    </form>
                </div>
                
                <div id="resultsContainer"></div>
            </div>
        </div>
        
        <script>
            document.addEventListener('DOMContentLoaded', () => {
                fetchMuseums();
            });

            async function fetchMuseums() {
                try {
                    const resp = await fetch('/api/museums');
                    if (!resp.ok) throw new Error('Failed to load museums');
                    const data = await resp.json();
                    const container = document.getElementById('activeApis');
                    if (!data.museums || data.museums.length === 0) {
                        container.innerHTML = '<div style="opacity:0.9">No active APIs</div>';
                        return;
                    }
                    const list = document.createElement('div');
                    list.className = 'apis-list';
                    data.museums.forEach(m => {
                        const item = document.createElement('div');
                        item.className = 'apis-item';
                        item.textContent = m;
                        list.appendChild(item);
                    });
                    container.innerHTML = '';
                    container.appendChild(list);
                } catch (err) {
                    const container = document.getElementById('activeApis');
                    container.innerHTML = '<div style="color:#a33">Unable to load APIs</div>';
                }
            }

            async function handleSearch(event) {
                event.preventDefault();
                
                const query = document.getElementById('query').value;
                const start_year = document.getElementById('start_year').value;
                const end_year = document.getElementById('end_year').value;
                
                const resultsContainer = document.getElementById('resultsContainer');
                resultsContainer.innerHTML = '<div class="loading"><div class="spinner"></div>Searching museums...</div>';
                
                try {
                    const params = new URLSearchParams({
                        query,
                        start_year,
                        end_year,
                        object_type: 'painting',
                        focus_on_provenance: true
                    });
                    
                    const response = await fetch(`/api/search?${params}`);
                    if (!response.ok) throw new Error('Search failed');
                    
                    const results = await response.json();
                    displayResults(results);
                } catch (error) {
                    resultsContainer.innerHTML = `<div class="error">Error: ${error.message}</div>`;
                }
            }
            
            function displayResults(data) {
                const resultsContainer = document.getElementById('resultsContainer');
                
                let html = `
                    <div class="results-section">
                        <div class="results-header">
                            <h2>Results</h2>
                            <div class="results-info">
                                Found <strong>${data.filtered_count}</strong> paintings (${data.search_duration.toFixed(2)}s)
                            </div>
                        </div>
                `;
                
                if (data.results.length === 0) {
                    html += '<div class="no-results">No paintings found matching your criteria.</div>';
                } else {
                    html += '<div class="painting-grid">';
                    
                    data.results.forEach(painting => {
                        const provenanceHTML = painting.provenance ? 
                            `<div class="painting-provenance">📜 Provenance available</div>` : '';
                        
                        const imageHTML = painting.image_url ?
                            `<img src="${painting.image_url}" alt="${painting.title}" onerror="this.style.display='none'">` :
                            '<div style="padding: 20px; text-align: center; color: #ccc;">No image</div>';
                        
                        html += `
                            <div class="painting-card">
                                <div class="painting-image">${imageHTML}</div>
                                <div class="painting-info">
                                    <div class="painting-title">${escapeHtml(painting.title)}</div>
                                    <div class="painting-artist">${escapeHtml(painting.artist)}</div>
                                    <div class="painting-date">${painting.date || painting.date_range || 'Date unknown'}</div>
                                    <div class="painting-museum">${escapeHtml(painting.source_museum)}</div>
                                    ${provenanceHTML}
                                    <a href="${painting.source_url}" target="_blank" class="painting-link">View in Museum →</a>
                                </div>
                            </div>
                        `;
                    });
                    
                    html += '</div>';
                }
                
                html += '</div>';
                resultsContainer.innerHTML = html;
            }
            
            function escapeHtml(text) {
                const div = document.createElement('div');
                div.textContent = text;
                return div.innerHTML;
            }
        </script>
    </body>
    </html>
    """
    return html_content


@app.get("/api/search", response_model=SearchResults)
async def search(
    query: str = Query(..., description="Search query"),
    start_year: int = Query(1800, description="Start year for date range"),
    end_year: int = Query(1999, description="End year for date range"),
    object_type: str = Query("painting", description="Object type (painting, print, etc)"),
    focus_on_provenance: bool = Query(True, description="Prioritize results with provenance data")
):
    """
    Search across all museum APIs
    """
    
    try:
        results = api_manager.search(
            query=query,
            start_year=start_year,
            end_year=end_year,
            object_type=object_type,
            focus_on_provenance=focus_on_provenance,
            search_all_apis=True
        )
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/api/museums")
async def list_museums():
    """List all available museums"""
    return {
        "museums": list(api_manager.clients.keys()),
        "total": len(api_manager.clients)
    }


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
