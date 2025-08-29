import fitz
import cv2
import numpy as np
from PIL import Image
import os
from typing import List, Tuple, Optional
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import ttk
import tempfile
import pytesseract
from PIL import ImageDraw

class PDFWatermarkRemover:
    def __init__(self):
        self.watermark_images: List[np.ndarray] = []
        self.branding_texts: List[str] = []
        
    def add_watermark_image(self, image_path: str) -> None:
        """Add a watermark image pattern to detect."""
        img = cv2.imread(image_path)
        if img is not None:
            self.watermark_images.append(img)
        else:
            raise ValueError(f"Could not load image: {image_path}")
    
    def add_branding_text(self, text: str) -> None:
        """Add a branding text pattern to detect."""
        if text and text not in self.branding_texts:
            self.branding_texts.append(text)
    
    def _detect_watermark_image(self, page_image: np.ndarray, watermark: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """Detect watermark image locations using template matching."""
        h_page, w_page = page_image.shape[:2]
        h_watermark, w_watermark = watermark.shape[:2]

        # Resize watermark if it's larger than the page
        if h_watermark > h_page or w_watermark > w_page:
            scaling_factor = min(h_page / h_watermark, w_page / w_watermark)
            new_w = int(w_watermark * scaling_factor)
            new_h = int(h_watermark * scaling_factor)
            watermark = cv2.resize(watermark, (new_w, new_h), interpolation=cv2.INTER_AREA)
            h_watermark, w_watermark = watermark.shape[:2] # Update dimensions after resizing

        if h_watermark > h_page or w_watermark > w_page:
             # This case should ideally not happen after the above resize, but as a safeguard:
             print("Warning: Watermark is still larger than the page after resizing.")
             return [] # Cannot perform template matching if watermark is larger

        result = cv2.matchTemplate(page_image, watermark, cv2.TM_CCOEFF_NORMED)
        threshold = 0.8
        locations = np.where(result >= threshold)
        
        matches = []
        h, w = watermark.shape[:2]
        for pt in zip(*locations[::-1]):
            matches.append((pt[0], pt[1], pt[0] + w, pt[1] + h))
        
        return matches
    
    def _find_text_instances(self, page: fitz.Page, text: str) -> List[Tuple[float, float, float, float]]:
        """Find instances of text on the page and return their coordinates."""
        text_instances = []
        text_blocks = page.search_for(text)
        
        for block in text_blocks:
            text_instances.append(block)
        
        return text_instances
    
    def _ocr_page(self, page: fitz.Page) -> List[Tuple[str, float, float, float, float]]:
        """Perform OCR on a page and return text with bounding boxes."""
        text_data = []
        
        # Render page to an image
        pix = page.get_pixmap()
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        
        # Perform OCR
        # output_type='dict' gives bounding box information
        ocr_results = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
        
        # Extract text and bounding boxes
        n_boxes = len(ocr_results['level'])
        for i in range(n_boxes):
            text = ocr_results['text'][i].strip()
            if text:
                x, y, w, h = (
                    ocr_results['left'][i],
                    ocr_results['top'][i],
                    ocr_results['width'][i],
                    ocr_results['height'][i],
                )
             
              
                rect = fitz.Rect(x, y, x + w, y + h)
                
                text_data.append((text, rect.x0, rect.y0, rect.x1, rect.y1))
                
        return text_data

    def process_pdf(self, input_path: str, output_path: str) -> None:
        """Process the PDF file and remove watermarks and branding text."""
        doc = fitz.open(input_path)
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            rects_to_redact = []

            page_text = page.get_text("text")
            is_image_based = len(page_text.strip()) < 50 

            if is_image_based:
                print(f"Page {page_num + 1} seems image-based, performing OCR.")
                ocr_data = self._ocr_page(page)
               
                for text, x0, y0, x1, y1 in ocr_data:
                    for branding_text in self.branding_texts:
                        if branding_text.lower() in text.lower(): 
                            rects_to_redact.append(fitz.Rect(x0, y0, x1, y1))

            else:
                print(f"Page {page_num + 1} seems text-based, using PyMuPDF text search.")
                 
                for text in self.branding_texts:
                    text_instances = self._find_text_instances(page, text)
                    for rect in text_instances:
                         rects_to_redact.append(rect)

          
            pix = page.get_pixmap()
            img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
            
           
            for watermark in self.watermark_images:
                matches = self._detect_watermark_image(img, watermark)
                for x1, y1, x2, y2 in matches:
                    
                    rects_to_redact.append(fitz.Rect(x1, y1, x2, y2))
            
         
            for rect in rects_to_redact:
                 page.draw_rect(rect, color=(1, 1, 1), fill=(1, 1, 1))

     
        doc.save(output_path)
        doc.close()

    def preview_page(self, input_path: str, page_num: int) -> Tuple[Image.Image, Image.Image]:
        """Preview a single page before and after removing watermarks."""
        doc = fitz.open(input_path)
        if page_num < 0 or page_num >= len(doc):
            raise ValueError("Invalid page number for preview.")
            
        page = doc[page_num]
        
        
        original_pix = page.get_pixmap()
        original_img = Image.frombytes("RGB", [original_pix.width, original_pix.height], original_pix.samples)
        
        rects_to_redact = []
        page_text = page.get_text("text")
        is_image_based = len(page_text.strip()) < 50

        if is_image_based:
            ocr_data = self._ocr_page(page)
            for text, x0, y0, x1, y1 in ocr_data:
                for branding_text in self.branding_texts:
                    if branding_text.lower() in text.lower():
                        rects_to_redact.append(fitz.Rect(x0, y0, x1, y1))
        else:
             for text in self.branding_texts:
                text_instances = self._find_text_instances(page, text)
                for rect in text_instances:
                     rects_to_redact.append(rect)
                     
   
        pix = page.get_pixmap()
        img_np = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
        for watermark in self.watermark_images:
            matches = self._detect_watermark_image(img_np, watermark)
            for x1, y1, x2, y2 in matches:
                rects_to_redact.append(fitz.Rect(x1, y1, x2, y2))
        
        modified_img = original_img.copy()

        draw = ImageDraw.Draw(modified_img)
        for rect in rects_to_redact:
  
            draw.rectangle([(rect.x0, rect.y0), (rect.x1, rect.y1)], fill="white")
            
        doc.close()
            
        return original_img, modified_img

class WatermarkRemoverGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("PDF Watermark Remover")
        self.root.geometry("600x400")
        
        self.remover = PDFWatermarkRemover()
        self.setup_gui()
    
    def setup_gui(self):

        ttk.Label(self.root, text="Select PDF File:").pack(pady=5)
        self.pdf_path = tk.StringVar()
        ttk.Entry(self.root, textvariable=self.pdf_path, width=50).pack(pady=5)
        ttk.Button(self.root, text="Browse", command=self.browse_pdf).pack(pady=5)
        
        ttk.Label(self.root, text="Add Watermark Images:").pack(pady=5)
        self.watermark_list = tk.Listbox(self.root, width=50, height=3)
        self.watermark_list.pack(pady=5)
        ttk.Button(self.root, text="Add Image", command=self.add_watermark_image).pack(pady=5)
        
        ttk.Label(self.root, text="Add Branding Text:").pack(pady=5)
        self.text_entry = ttk.Entry(self.root, width=50)
        self.text_entry.pack(pady=5)
        ttk.Button(self.root, text="Add Text", command=self.add_branding_text).pack(pady=5)
        
        ttk.Button(self.root, text="Process PDF", command=self.process_pdf).pack(pady=20)
    
    def browse_pdf(self):
        filename = filedialog.askopenfilename(filetypes=[("PDF files", "*.pdf")])
        if filename:
            self.pdf_path.set(filename)
    
    def add_watermark_image(self):
        filename = filedialog.askopenfilename(filetypes=[("Image files", "*.png *.jpg *.jpeg")])
        if filename:
            try:
                self.remover.add_watermark_image(filename)
                self.watermark_list.insert(tk.END, os.path.basename(filename))
            except Exception as e:
                messagebox.showerror("Error", str(e))
    
    def add_branding_text(self):
        text = self.text_entry.get().strip()
        if text:
            self.remover.add_branding_text(text)
            self.text_entry.delete(0, tk.END)
    
    def process_pdf(self):
        input_path = self.pdf_path.get()
        if not input_path:
            messagebox.showerror("Error", "Please select a PDF file")
            return
        
        output_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            initialfile="cleaned_" + os.path.basename(input_path)
        )
        
        if output_path:
            try:
                self.remover.process_pdf(input_path, output_path)
                messagebox.showinfo("Success", "PDF processing completed successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"An error occurred: {str(e)}")
    
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = WatermarkRemoverGUI()
    app.run() 