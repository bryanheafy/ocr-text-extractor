# OCR Text Extractor & Cleaner (PDF / Images / PPTX → DOCX)

Desktop application built with Python (Tkinter) to extract text via OCR from scanned PDFs, images and PPTX files, and prepare it for further cleaning with AI. It is designed for academic and business documents where the source is often a scanned file.

## Features

- Simple desktop GUI using **Tkinter**.
- Supports:
  - Scanned PDFs
  - Images (JPG/PNG)
  - PowerPoint presentations (PPTX)
- Text extraction with **PaddleOCR**.
- Initial normalization layer:
  - Fixes common OCR errors (misread years, organizations, truncated words, etc.).
  - Produces cleaner text ready for a second AI-based cleaning pass.
- Export to DOCX / TXT.

## Requirements

- Windows
- Anaconda / Miniconda (recommended)
- Python 3.10+

## Installation

Clone the repository:

```bash
git clone https://github.com/bryanheafy/ocr-text-extractor.git
cd "Extraccion de Texto"
