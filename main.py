'''
Main app for testing purposes on Anvil
'''

from datetime import datetime
import os

from fastapi import FastAPI, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pymongo import MongoClient
from pydantic import BaseModel

class DaneEntry(BaseModel):
    value: str

app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this to your frontend URL in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB connection
# Default to localhost for local dev, override with env var for production
MONGO_URI = os.getenv("MONGO_URI", "mongodb://admin:password123@localhost:27017/")
client = MongoClient(MONGO_URI)
db = client["biotools"]
collection = db["dane_entries"]

@app.get("/")
async def home():
    return {"message": "Hi"}

@app.get("/home")
async def home_alias():
    return {"message": "Hi"}

@app.get("/dane", response_class=HTMLResponse)
async def dane():
    # Get all entries from database
    entries = list(collection.find({}, {"_id": 0, "value": 1, "timestamp": 1}).sort("timestamp", -1))

    # Build entries HTML
    entries_html = ""
    for entry in entries:
        timestamp = entry.get("timestamp", "Unknown")
        value = entry.get("value", "")
        entries_html += f"<li>{value} <small>({timestamp})</small></li>"

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Hi Dane</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                max-width: 600px;
                margin: 50px auto;
                padding: 20px;
            }}
            h1 {{
                color: #333;
            }}
            form {{
                margin: 20px 0;
            }}
            input[type="text"] {{
                padding: 10px;
                font-size: 16px;
                width: 300px;
                border: 2px solid #ddd;
                border-radius: 4px;
            }}
            button {{
                padding: 10px 20px;
                font-size: 16px;
                background-color: #007bff;
                color: white;
                border: none;
                border-radius: 4px;
                cursor: pointer;
            }}
            button:hover {{
                background-color: #0056b3;
            }}
            ul {{
                list-style-type: none;
                padding: 0;
            }}
            li {{
                padding: 8px;
                border-bottom: 1px solid #eee;
            }}
            small {{
                color: #666;
            }}
        </style>
    </head>
    <body>
        <h1>Hi Dane</h1>
        <form method="POST" action="/dane">
            <input type="text" name="value" placeholder="Enter a value..." required>
            <button type="submit">Submit</button>
        </form>
        <h2>Saved Entries:</h2>
        <ul>
            {entries_html if entries_html else "<li>No entries yet</li>"}
        </ul>
    </body>
    </html>
    """
    return html_content

@app.post("/dane", response_class=HTMLResponse)
async def dane_post(value: str = Form(...)):
    # Save to database
    entry = {
        "value": value,
        "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    }
    collection.insert_one(entry)

    # Redirect to GET endpoint to show updated list
    return """
    <html>
    <head>
        <meta http-equiv="refresh" content="0;url=/dane">
    </head>
    </html>
    """

@app.get("/api/dane/entries")
async def get_dane_entries():
    """Get all dane entries as JSON"""
    entries = list(collection.find({}, {"_id": 0, "value": 1, "timestamp": 1}).sort("timestamp", -1))
    return {"entries": entries}

@app.post("/api/dane/entries")
async def create_dane_entry(entry: DaneEntry):
    """Create a new dane entry"""
    new_entry = {
        "value": entry.value,
        "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    }
    collection.insert_one(new_entry)
    return {"success": True, "entry": {"value": new_entry["value"], "timestamp": new_entry["timestamp"]}}

@app.get("/help")
async def help():
    return {
        "message": "Available endpoints",
        "endpoints": {
            "/": "Home page",
            "/home": "Home page (alias)",
            "/dane": "Personal page with database input",
            "/api/dane/entries": "Get all dane entries (JSON)",
            "/help": "This help page"
        }
    }
