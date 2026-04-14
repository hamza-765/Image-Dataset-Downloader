import asyncio
import httpx
import aiofiles
from pathlib import Path
from PIL import Image
import io
import hashlib
from ..config import RAW_DIR
from ..db.database import add_image

async def download_image(session, url, idx):
    """Download a single image and save it to disk."""
    try:
        resp = await session.get(url, timeout=10)
        resp.raise_for_status()
        content = resp.content
        # Basic validation: check if it's an image
        img = Image.open(io.BytesIO(content))
        img.verify()   # Verify integrity
        # Compute a hash for dedup later (optional)
        file_hash = hashlib.sha256(content).hexdigest()
        # Save to disk
        filename = f"{idx}_{file_hash[:8]}.jpg"
        filepath = RAW_DIR / filename
        async with aiofiles.open(filepath, 'wb') as f:
            await f.write(content)
        # Store metadata in DB
        add_image(filepath=str(filepath), source_url=url, width=img.width, height=img.height)
        print(f"Downloaded: {filename}")
        return True
    except Exception as e:
        print(f"Failed to download {url}: {e}")
        return False

async def scrape_images(urls, max_concurrent=10):
    """Asynchronously download a list of image URLs."""
    async with httpx.AsyncClient() as client:
        semaphore = asyncio.Semaphore(max_concurrent)
        async def bounded_download(url, idx):
            async with semaphore:
                return await download_image(client, url, idx)
        tasks = [bounded_download(url, i) for i, url in enumerate(urls)]
        results = await asyncio.gather(*tasks)
    return sum(results)  # number of successful downloads

# Example usage
if __name__ == "__main__":
    test_urls = [...]  # populate from your scraping logic
    asyncio.run(scrape_images(test_urls))