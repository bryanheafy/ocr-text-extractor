import os
import tkinter as tk
from tkinter import filedialog, messagebox

from paddleocr import PaddleOCR
import paddle
from pptx import Presentation
import fitz  # PyMuPDF
from PIL import Image
import unicodedata
import re


def extraer_texto_pptx(ruta_pptx):
    try:
        prs = Presentation(ruta_pptx)
        texto_completo = []
        for slide_num, slide in enumerate(prs.slides, start=1):
            texto_slide = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    texto_slide.append(shape.text.strip())
            if texto_slide:
                texto_completo.append(f"--- Diapositiva {slide_num} ---")
                texto_completo.extend(texto_slide)
        return "\n".join(texto_completo)
    except Exception as e:
        return f"Error al leer PPTX: {e}"


def slugify(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^A-Za-z0-9._-]+", "_", text)
    return text[:40]


def pdf_a_imagenes_temporales(pdf_path, out_dir, zoom=2.0):
    os.makedirs(out_dir, exist_ok=True)
    doc = fitz.open(pdf_path)
    nombres_imgs = []

    base_pdf = os.path.splitext(os.path.basename(pdf_path))[0]
    base_slug = slugify(base_pdf)

    for i, page in enumerate(doc, start=1):
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img_name = f"{base_slug}_pag_{i:03}.jpg"
        img_path = os.path.join(out_dir, img_name)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        img.save(img_path, "JPEG", quality=95)
        nombres_imgs.append(img_path)

    doc.close()
    return nombres_imgs


def ocr_imagen(ruta_img, ocr):
    # Usamos la API nueva predict
    result = ocr.predict(ruta_img)
    if not result:
        return ""

    page_res = result[0]

    textos = []

    # Caso 1: formato dict (predict moderno)
    if isinstance(page_res, dict):
        # Algunos modelos devuelven rec_texts (lista) u rec_text (string)
        if "rec_texts" in page_res and page_res["rec_texts"] is not None:
            textos = page_res["rec_texts"]
        elif "rec_text" in page_res and page_res["rec_text"] is not None:
            textos = [page_res["rec_text"]]

    # Caso 2: formato antiguo tipo lista [[box, (text, score)], ...]
    if not textos and isinstance(page_res, list):
        for line in page_res:
            if len(line) >= 2 and isinstance(line[1], (list, tuple)):
                txt = line[1][0]
                if txt and str(txt).strip():
                    textos.append(str(txt).strip())

    textos = [t for t in textos if t and str(t).strip()]
    return "\n".join(textos)


def extraer_de_un_archivo(input_path, ocr):
    ext = os.path.splitext(input_path)[1].lower()

    if ext == ".pptx":
        texto = extraer_texto_pptx(input_path)
        bloque_titulo = f"PPTX: {os.path.basename(input_path)}"

    elif ext == ".pdf":
        tmp_dir = os.path.join(os.path.dirname(input_path), "_tmp_pdf_paginas")
        paginas_imgs = pdf_a_imagenes_temporales(input_path, tmp_dir)

        textos_paginas = []
        for num_pag, img_ruta in enumerate(paginas_imgs, start=1):
            print(f"[PDF] {os.path.basename(input_path)} - OCR página {num_pag}/{len(paginas_imgs)}")
            try:
                txt_pag = ocr_imagen(img_ruta, ocr)
            except Exception as e:
                print(f"  Error OCR en {img_ruta}: {e}")
                continue
            if txt_pag.strip():
                textos_paginas.append(
                    f"--- Página {num_pag} ---\n{txt_pag}"
                )

        texto = "\n\n".join(textos_paginas)
        bloque_titulo = f"PDF: {os.path.basename(input_path)}"

        # limpiar temporales
        for img_ruta in paginas_imgs:
            try:
                os.remove(img_ruta)
            except OSError:
                pass
        try:
            os.rmdir(tmp_dir)
        except OSError:
            pass

    else:
        texto = ocr_imagen(input_path, ocr)
        bloque_titulo = f"IMAGEN: {os.path.basename(input_path)}"

    bloque = (
        f"\n{'='*80}\n"
        f"{bloque_titulo}\n"
        f"{'='*80}\n\n"
        f"{texto}\n\n"
    )
    return bloque


# ---------- GUI múltiple + TXT consolidado ----------

def main_gui():
    root = tk.Tk()
    root.title("OCR Paddle – múltiple (TXT consolidado)")
    root.geometry("520x230")
    root.resizable(False, False)

    selected_inputs = []  # lista de archivos
    selected_output_file = tk.StringVar()

    def seleccionar_inputs():
        filetypes = (
            ("Documentos", "*.pptx *.pdf *.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff"),
            ("Todos los archivos", "*.*"),
        )
        filenames = filedialog.askopenfilenames(
            title="Selecciona uno o varios archivos",
            filetypes=filetypes
        )
        if filenames:
            nonlocal selected_inputs
            selected_inputs = list(filenames)
            texto = f"{len(selected_inputs)} archivo(s) seleccionado(s)"
            lbl_inputs.config(text=texto)

    def seleccionar_output_file():
        default_name = "lote_ocr.txt"
        filename = filedialog.asksaveasfilename(
            title="Guardar TXT consolidado como...",
            defaultextension=".txt",
            initialfile=default_name,
            filetypes=(("Text files", "*.txt"), ("All files", "*.*"))
        )
        if filename:
            selected_output_file.set(filename)

    def ejecutar():
        if not selected_inputs:
            messagebox.showerror("Error", "Selecciona primero uno o varios archivos de entrada.")
            return
        out_file = selected_output_file.get()
        if not out_file:
            messagebox.showerror("Error", "Selecciona el archivo TXT de salida.")
            return

        print("¿Paddle con CUDA?:", paddle.device.is_compiled_with_cuda())
        ocr = PaddleOCR(lang='es')  # usa modelo latino por defecto

        with open(out_file, "w", encoding="utf-8") as f_out:
            for in_path in selected_inputs:
                nombre = os.path.basename(in_path)
                print(f"\n[PROCESANDO] {nombre}")
                try:
                    bloque = extraer_de_un_archivo(in_path, ocr)
                except Exception as e:
                    print(f"  Error procesando {nombre}: {e}")
                    bloque = (
                        f"\n{'='*80}\n"
                        f"ERROR: {nombre}\n"
                        f"{'='*80}\n\n"
                        f"{e}\n\n"
                    )
                f_out.write(bloque)

        messagebox.showinfo("Listo", f"Procesados {len(selected_inputs)} archivo(s).\nTXT consolidado en:\n{out_file}")

    frame = tk.Frame(root, padx=10, pady=10)
    frame.pack(fill="both", expand=True)

    tk.Label(frame, text="Archivos a procesar (PPTX / PDF / imagen):").grid(row=0, column=0, sticky="w")
    lbl_inputs = tk.Label(frame, text="Ningún archivo seleccionado", fg="gray")
    lbl_inputs.grid(row=1, column=0, sticky="w")
    tk.Button(frame, text="Seleccionar archivos...", command=seleccionar_inputs).grid(row=1, column=1, padx=10)

    tk.Label(frame, text="Archivo TXT consolidado de salida:").grid(row=2, column=0, sticky="w", pady=(15, 0))
    tk.Entry(frame, textvariable=selected_output_file, width=45).grid(row=3, column=0, padx=(0, 5))
    tk.Button(frame, text="Seleccionar archivo...", command=seleccionar_output_file).grid(row=3, column=1, padx=10)

    tk.Button(frame, text="Ejecutar OCR en todos", command=ejecutar,
              bg="#4caf50", fg="white").grid(row=4, column=0, columnspan=2, pady=20)

    root.mainloop()


if __name__ == "__main__":
    main_gui()
