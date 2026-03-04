@echo off

REM Activar entorno con conda (ajusta la ruta base si tu anaconda está en otro lado)
CALL "C:\Users\bryan\miniconda3\Scripts\activate.bat" paddle_env

REM Ir a la carpeta del proyecto (directorio donde está este .bat)
cd /d "%~dp0"

REM Ejecutar tu script principal
python final_ocr.py

REM Mantener la ventana abierta al final
pause