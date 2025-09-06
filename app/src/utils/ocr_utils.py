import base64
import mimetypes
from bs4 import BeautifulSoup

def check_file_type(filename=None):
    file_type, _ = mimetypes.guess_type(filename)
    if file_type:
        if file_type.startswith("image"):
            return "Image"
        elif file_type == "application/pdf":
            return "PDF"
    return "Unknown"

def encode_pdf(file):
    try:
        return base64.b64encode(file).decode("utf-8")
    except Exception as e:
        raise e

def strip_html(text):
    return BeautifulSoup(text, "html.parser").get_text()
