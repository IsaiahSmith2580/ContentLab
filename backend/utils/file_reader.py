from docx import Document
from PyPDF2 import PdfReader

def read_pdf(file_stream):
    reader = PdfReader(file_stream)
    text = ""
    for page in reader.pages:
        if page.extract_text():
            text += page.extract_text()
    return text

def read_docx(file_stream):
    document = Document(file_stream)
    text = ""
    for paragraph in document.paragraphs:
        text += paragraph.text + "\n"
    return text