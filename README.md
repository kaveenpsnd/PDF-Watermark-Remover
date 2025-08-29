# PDF Watermark Remover

A Python application that removes watermarks and branding text/images from PDF files.

## Features

- Remove watermark images from PDF files
- Remove branding text from PDF files
- User-friendly GUI interface
- Support for multiple watermark patterns and text strings
- Preserves PDF layout and content

## Installation

1. Make sure you have Python 3.7+ installed on your system
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. Run the script:
   ```bash
   python pdf_watermark_remover.py
   ```

2. Using the GUI:
   - Click "Browse" to select the PDF file you want to process
   - Click "Add Image" to add watermark images to detect and remove
   - Enter branding text in the text field and click "Add Text" to add text patterns to remove
   - Click "Process PDF" to start the watermark removal process
   - Choose where to save the cleaned PDF file

## How it Works

The application uses the following techniques to remove watermarks:

1. For watermark images:
   - Uses OpenCV's template matching to detect watermark patterns
   - Covers detected watermarks with white rectangles

2. For branding text:
   - Uses PyMuPDF's text search functionality to locate text instances
   - Covers detected text with white rectangles

## Notes

- The watermark detection accuracy depends on the quality and consistency of the watermark patterns
- Text detection is case-sensitive
- The application preserves the original PDF layout and content
- Processing time may vary depending on the PDF size and number of pages

## Requirements

- Python 3.7+
- PyMuPDF
- OpenCV
- Pillow
- NumPy
- Tkinter (usually comes with Python) 