import os
import json
import csv
import re

# --- CONFIGURACIÓN ---
INPUT_DIR = "ingles"
OUTPUT_DIR = "textos"
CSV_FILE = os.path.join(OUTPUT_DIR, "traduccion.csv")
REF_FILE = os.path.join(OUTPUT_DIR, "referencias.json")

# Marcadores para la división de texto normal
MARKERS = [
    "<T>", "</T>", "<A>", "</A>", "{i}", "{/i}", "<R>", "</R>", "<B>", "</B>",
    "<color=#ff003c>", "</color>", "<P>", "</P>", "<R2>", "</R2>", "<i>", "</i>",
    "<W>", "</W>", "<G>", "</G>", "<Y>", "</Y>"
]
PLACEHOLDER_PATTERN = r'{\w+}'
IGNORE_PATTERN = r'^{\w+}$'

# Patrón específico para el caso \\"texto\\"
# Captura (grupo 1: \\")(grupo 2: el texto)(grupo 3: \\")
QUOTE_CASE_PATTERN = re.compile(r'(\\\\")(.*)(\\\\")')

# --- LÓGICA PRINCIPAL ---

def create_fallback_extraction_pattern():
    """Crea el patrón regex para los casos que no son el de las comillas."""
    escaped_markers = [re.escape(m) for m in MARKERS]
    full_pattern = "|".join(escaped_markers + [PLACEHOLDER_PATTERN])
    return f'({full_pattern})'

def process_file_content(content, filename, all_references, csv_data, csv_id_counter):
    """Extrae texto y aplica reglas, con manejo especial para comillas."""

    english_texts = re.findall(r'\\"English\\":\\"(.*?)\\"', content)

    fallback_pattern = create_fallback_extraction_pattern()

    file_references = []

    for index, raw_text in enumerate(english_texts):
        # Ignorar si está vacío o es un placeholder a ignorar
        temp_unescaped = raw_text.replace('\\"', '"')
        if not raw_text or re.fullmatch(IGNORE_PATTERN, temp_unescaped):
            continue

        structure = []
        has_text_to_translate = False

        # Intento de hacer match con el caso especial \\"texto\\"
        quote_match = QUOTE_CASE_PATTERN.fullmatch(raw_text)

        if quote_match:
            # Caso especial: El texto entero coincide con \\"texto\\"
            marker1 = quote_match.group(1)
            text_part = quote_match.group(2)
            marker2 = quote_match.group(3)

            structure.append({"type": "marker", "value": marker1})
            structure.append({"type": "text", "csv_id": csv_id_counter})
            structure.append({"type": "marker", "value": marker2})

            csv_data.append([csv_id_counter, text_part])
            csv_id_counter += 1
            has_text_to_translate = True
        else:
            # Lógica de división normal para todos los demás casos
            parts = re.split(fallback_pattern, raw_text)
            for part in parts:
                if not part:
                    continue

                is_marker = re.fullmatch(fallback_pattern, part)

                if is_marker:
                    structure.append({"type": "marker", "value": part})
                else:
                    structure.append({"type": "text", "csv_id": csv_id_counter})
                    csv_data.append([csv_id_counter, part])
                    csv_id_counter += 1
                    has_text_to_translate = True

        if has_text_to_translate:
            file_references.append({
                "source_file": filename,
                "original_index_in_file": index,
                "structure": structure
            })

    if file_references:
        all_references.extend(file_references)

    return csv_id_counter

def main():
    if not os.path.exists(INPUT_DIR):
        print(f"ERROR: El directorio de entrada '{INPUT_DIR}' no existe.")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    all_references = []
    csv_data = []
    csv_id_counter = 1

    print("Iniciando proceso de extracción (lógica final)...")
    for filename in os.listdir(INPUT_DIR):
        if filename.endswith(".txt"):
            filepath = os.path.join(INPUT_DIR, filename)
            print(f"Procesando archivo: {filename}")
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                csv_id_counter = process_file_content(content, filename, all_references, csv_data, csv_id_counter)
            except Exception as e:
                print(f"ERROR: No se pudo procesar el archivo {filename}. Error: {e}")

    with open(CSV_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['ID', 'Text'])
        writer.writerows(csv_data)
    print(f"Se ha creado el archivo CSV en: {CSV_FILE}")

    with open(REF_FILE, 'w', encoding='utf-8') as f:
        json.dump(all_references, f, indent=4, ensure_ascii=False)
    print(f"Se ha creado el archivo de referencias en: {REF_FILE}")

    print("\nProceso de extracción completado.")

if __name__ == "__main__":
    main()
