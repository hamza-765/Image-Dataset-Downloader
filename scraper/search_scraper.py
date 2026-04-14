import asyncio
import httpx
import aiofiles
from pathlib import Path
from PIL import Image
import io
import hashlib
import time
import random

# Use the new package name if installed, else fallback
try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

from ..config import RAW_DIR
from ..db.database import add_image

async def download_image(session, url, idx, query, max_retries=2):
    """Download a single image, validate, and save."""
    for attempt in range(max_retries + 1):
        try:
            resp = await session.get(url, timeout=15)
            resp.raise_for_status()
            content = resp.content
            # Basic validation: check if it's an image
            img = Image.open(io.BytesIO(content))
            img.verify()
            # Compute hash for dedup later
            file_hash = hashlib.sha256(content).hexdigest()
            # Save with meaningful name: query_<index>_<hash>.jpg
            filename = f"{query.replace(' ', '_')}_{idx}_{file_hash[:8]}.jpg"
            filepath = RAW_DIR / filename
            async with aiofiles.open(filepath, 'wb') as f:
                await f.write(content)
            # Store metadata in DB
            add_image(filepath=str(filepath), source_url=url, width=img.width, height=img.height)
            print(f"Downloaded: {filename}")
            return True
        except Exception as e:
            if attempt < max_retries:
                wait = 2 ** attempt + random.uniform(0, 1)
                print(f"Retry {attempt+1} for {url} after {wait:.2f}s: {e}")
                await asyncio.sleep(wait)
            else:
                print(f"Failed to download {url}: {e}")
                return False

def search_images_with_retry(query, max_results, max_retries=3):
    """Synchronous function to search images with retry on rate limit."""
    for attempt in range(max_retries + 1):
        try:
            with DDGS() as ddgs:
                results = list(ddgs.images(query, max_results=max_results))
                return results
        except Exception as e:
            if "Ratelimit" in str(e) or "403" in str(e):
                wait = 2 ** attempt + random.uniform(0, 1)
                print(f"Rate limit hit, retry {attempt+1} in {wait:.2f}s...")
                time.sleep(wait)
            else:
                print(f"Search error: {e}")
                return []
    return []

async def search_and_download(query, max_images=100, max_concurrent=10):
    """
    Search DuckDuckGo for images of the given query and download them.
    """
    # Get image URLs with retry
    results = search_images_with_retry(query, max_images)
    urls = [r['image'] for r in results if 'image' in r]
    print(f"Found {len(urls)} images for '{query}'.")

    if not urls:
        print("No images found. Exiting.")
        return 0

    # Download asynchronously
    async with httpx.AsyncClient() as client:
        semaphore = asyncio.Semaphore(max_concurrent)
        async def bounded_download(url, idx):
            async with semaphore:
                return await download_image(client, url, idx, query)
        tasks = [bounded_download(url, i) for i, url in enumerate(urls)]
        results = await asyncio.gather(*tasks)
    success = sum(results)
    print(f"Downloaded {success} out of {len(urls)} images.")
    return success

if __name__ == "__main__":
    # Example usage
    asyncio.run(search_and_download("Mickey Mouse", max_images=20))