import fitz
import os

# ==========================================
# PATHS
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

PDF_PATH = os.path.join(
    BASE_DIR,
    "2606.11215v1.pdf"
)

# ==========================================
# EXTRACT TEXT
# ==========================================

def extract_text(pdf_path):

    try:

        with fitz.open(pdf_path) as doc:

            text = ""

            for page in doc:

                text += page.get_text()

        return text.strip()

    except Exception as e:

        print(f"Error reading PDF: {e}")

        return ""


# ==========================================
# TEST
# ==========================================

if __name__ == "__main__":

    print("Reading PDF...")

    text = extract_text(PDF_PATH)

    if not text:

        print("No text extracted.")

    else:

        output_file = os.path.join(

            BASE_DIR,

            "paper_text.txt"

        )

        with open(

            output_file,

            "w",

            encoding="utf-8"

        ) as f:

            f.write(text)

        print(f"Text saved to: {output_file}")

        print(f"Total characters: {len(text)}")

        print(f"Total words: {len(text.split())}")

        print("\n===== FIRST 2000 CHARACTERS =====\n")

        print(text[:2000])