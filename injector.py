import os
import json
import csv
import re
from collections import defaultdict

# --- CONFIGURACIÓN ---
INPUT_DIR_ORIGINAL = "ingles"
INPUT_DIR_TEXTS = "textos"
OUTPUT_DIR = "espanol"

CSV_FILE = os.path.join(INPUT_DIR_TEXTS, "traduccion.csv")
REF_FILE = os.path.join(INPUT_DIR_TEXTS, "referencias.json")

# --- LÓGICA PRINCIPAL ---

def load_translations():
    """Carga el archivo CSV de traducciones en un diccionario."""
    translations = {}
    try:
        with open(CSV_FILE, 'r', newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            next(reader)  # Omitir la cabecera
            for row in reader:
                if row:
                    translations[int(row[0])] = row[1]
    except FileNotFoundError:
        print(f"ERROR: El archivo de traducciones '{CSV_FILE}' no fue encontrado.")
        return None
    return translations

def reconstruct_text(structure, translations):
    """Reconstruye un bloque de texto usando la estructura y las traducciones."""
    new_text = []
    for part in structure:
        if part["type"] == "text":
            csv_id = part["csv_id"]
            translated_part = translations.get(csv_id)
            if translated_part is None:
                print(f"ADVERTENCIA: No se encontró traducción para el ID {csv_id}. Se usará texto vacío.")
                translated_part = ""
            new_text.append(translated_part)
        elif part["type"] == "marker":
            new_text.append(part["value"])
    return "".join(new_text)

def main():
    """Función principal del script de inyección."""
    translations = load_translations()
    if translations is None:
        return

    try:
        with open(REF_FILE, 'r', encoding='utf-8') as f:
            references = json.load(f)
    except FileNotFoundError:
        print(f"ERROR: El archivo de referencias '{REF_FILE}' no fue encontrado.")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Agrupar referencias por archivo de origen
    refs_by_file = defaultdict(list)
    for ref in references:
        refs_by_file[ref['source_file']].append(ref)

    print("Iniciando proceso de inyección...")

    for filename, refs in refs_by_file.items():
        original_filepath = os.path.join(INPUT_DIR_ORIGINAL, filename)
        output_filepath = os.path.join(OUTPUT_DIR, filename)

        try:
            with open(original_filepath, 'r', encoding='utf-8') as f:
                content = f.read()
        except FileNotFoundError:
            print(f"ADVERTENCIA: No se encontró el archivo original '{original_filepath}'. Saltando.")
            continue

        print(f"Procesando archivo: {filename}")

        # Encontrar todos los textos originales para reemplazarlos en orden
        original_texts = re.findall(r'\\"English\\":\\"(.*?)\\"', content)

        if len(original_texts) != len(refs):
            print(f"ADVERTENCIA: Desajuste en el número de textos para '{filename}'.")
            print(f"Se encontraron {len(original_texts)} textos en el archivo, pero hay {len(refs)} referencias.")
            continue

        # Reemplazar cada texto en orden
        # Este enfoque es más simple y robusto que reemplazar el bloque completo.
        new_content = content
        for i, ref in enumerate(refs):
            original_text_raw = original_texts[i]
            new_text_escaped = reconstruct_text(ref['structure'], translations)

            # Reemplazamos solo el contenido del texto, no el bloque que lo rodea.
            new_content = new_content.replace(original_text_raw, new_text_escaped, 1)

        content = new_content

        # Guardar el archivo modificado
        with open(output_filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Archivo traducido guardado en: {output_filepath}")

    print("\nProceso de inyección completado.")

if __name__ == "__main__":
    main()
