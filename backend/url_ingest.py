import os
import requests
from urllib.parse import urlparse

from pdf_ingest import ingest_pdf

# ==========================================
# PATHS
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_FOLDER = os.path.join(
    BASE_DIR,
    "..",
    "uploads"
)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ==========================================
# URL INGESTION
# ==========================================

def ingest_url(url):

    # Only direct PDF URLs
    if ".pdf" not in url.lower():

        return {

            "type": "unsupported",

            "message": "Currently only direct PDF URLs are supported."

        }

    filename = os.path.basename(

        urlparse(url).path

    )

    if not filename:

        filename = "downloaded_paper.pdf"

    elif not filename.lower().endswith(".pdf"):

        filename += ".pdf"

    pdf_path = os.path.join(

        UPLOAD_FOLDER,

        filename

    )

    try:

        response = requests.get(

            url,

            timeout=30,

            stream=True

        )

        response.raise_for_status()

        content_type = response.headers.get(

            "Content-Type",

            ""

        )

        if "pdf" not in content_type.lower():

            return {

                "type": "unsupported",

                "message": "The provided URL is not a valid PDF."

            }

        print("=" * 60)
        print("Saving URL PDF to:")
        print(pdf_path)
        print("=" * 60)

        with open(pdf_path, "wb") as f:

            for chunk in response.iter_content(chunk_size=8192):

                if chunk:

                    f.write(chunk)

        print("\n========== INGESTING URL PDF ==========")
        print(f"Paper : {filename}")

        chunks = ingest_pdf(pdf_path)

        print(f"Chunks: {chunks}")

        return {

            "type": "pdf",

            "filename": filename,

            "chunks": chunks

        }

    except requests.exceptions.RequestException as e:

        return {

            "type": "error",

            "message": f"Download failed: {str(e)}"

        }

    except Exception as e:

        return {

            "type": "error",

            "message": str(e)

        }