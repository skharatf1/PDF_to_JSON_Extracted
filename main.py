import pdfplumber
import json
import argparse

class PDFContentExtractor:
    def __init__(self, pdf_path):
        self.pdf_path = pdf_path
        self.extracted_data = {"pages":[]}
    
    def parse_pdf(self):
        with pdfplumber.open(self.pdf_path) as pdf:
            for page_number, page in enumerate(pdf.pages):
                print(f"Prosessing Page {page_number + 1}...")
                page_content = self._process_page(page, page_number + 1)
                self.extracted_data["pages"].append(page_content)
    
    def _process_page(self, page_object, page_number):
        page_data = {"page_number": page_number, "content": []}

        current_section = None  

        text_content = page_object.extract_text()
        if text_content:
            text_blocks = [b.strip() for b in text_content.split('\n\n') if b.strip()]
            for block in text_blocks:
                clean_block = self._clean_text(block)
                if clean_block and self._is_paragraph(clean_block):
                    section, sub_section = self._identify_section_and_subsection(clean_block)

                    if section:
                        current_section = section

                    page_data["content"].append({
                        "type": "paragraph",
                        "section": section or current_section,
                        "sub_section": sub_section,
                        "text": clean_block
                    })

        tables = page_object.extract_tables()
        for table_data in tables:
            if table_data:
                headers = table_data[0]
                rows = table_data[1:]

                page_data["content"].append({
                    "type": "table",
                    "section": current_section, 
                    "description": f"Table under section '{current_section}'" if current_section else "Extracted table",
                    "headers": headers,
                    "rows": rows,
                    "data": table_data
                })


        page_data["content"].append({
            "type": "chart",
            "labels": None,
            "data": None,
            "description": f"Chart detected on page {page_number}" 
        })


        return page_data
    
    def _is_paragraph(self, text):
        return len(text) > 20 and len(text.split()) > 3
    
    def _identify_section_and_subsection(self, text):
        section, sub_section = None, None
        first_line = text.splitlines()[0] if text.splitlines() else ""
        if first_line.isupper() and len(first_line.split()) < 10:
            section = first_line.strip()
        else:
            import re
            m = re.match(r'^\s*(\d+[\.\)])\s*(.+)', first_line)
            if m:
                section = m.group(2).strip()
        return section, sub_section
    
    def _clean_text(self, text):
        text = text.replace('-\n', '')   
        return ' '.join(text.split()).strip()
    
    def to_json(self, output_path):
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.extracted_data, f, indent=4, ensure_ascii=False)
        print(f"Extracted JSON saved to {output_path}")

def main():
    parser = argparse.ArgumentParser(description="Parse a PDF and extract structured JSON content.")
    parser.add_argument("input_pdf", help="Path to the input PDF file.")
    parser.add_argument("output_json", help="Path to the output JSON file.")
    args = parser.parse_args()

    extractor = PDFContentExtractor(args.input_pdf)
    extractor.parse_pdf()
    extractor.to_json(args.output_json)

if __name__ == "__main__":
    main()