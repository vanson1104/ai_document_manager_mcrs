import re
from io import BytesIO

from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl
from docx.table import Table

async def split_text_to_sections(text):
    # Mẫu khớp với "I", "II", "III", ..., hoặc "Phần I", "Phần II", ...
    pattern = r'(?im)^(phần\s+)?(I{1,3}|IV|V|VI|VII|VIII|IX|X+)\b.*$'

    matches = list(re.finditer(pattern, text))

    sections = []
    for i in range(len(matches)):
        start = matches[i].start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        section_text = text[start:end].strip()
        sections.append(section_text)

    return sections

def extract_table_as_text(table):
    table_text = ""
    for row in table.rows:
        row_text = [cell.text.strip() for cell in row.cells]
        table_text += " | ".join(row_text) + "\n"
    return table_text

def int_to_roman(num):
    val = [1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1]
    syb = ["M", "CM", "D", "CD", "C", "XC", "L", "XL", "X", "IX", "V", "IV", "I"]
    roman_num = ''
    i = 0
    while num > 0:
        for _ in range(num // val[i]):
            roman_num += syb[i]
            num -= val[i]
        i += 1
    return roman_num

def iter_block_items(parent):
    for child in parent.element.body.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, parent)
        elif isinstance(child, CT_Tbl):
            yield Table(child, parent)

def has_numbering(text):
    roman_pattern = r"^(M{0,4}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3}))\."
    decimal_pattern = r"^\d+(\.\d+)*\."
    return re.match(roman_pattern, text, flags=re.IGNORECASE) or re.match(decimal_pattern, text)

async def extract_headings_with_content_and_tables(_file_content):
        doc = Document(BytesIO(_file_content))
        results = []
        current_roman = 0
        current_arabic = 0
        current_decimal = [0, 0, 0]

        current_heading = None

        for block in iter_block_items(doc):
            if isinstance(block, Paragraph) and block.style.name.startswith('Heading'):
                text = block.text.strip()
                level = int(block.style.name[-1])

                if current_heading:
                    results.append(current_heading)

                if has_numbering(text):
                    # Heading đã có số thứ tự → giữ nguyên toàn bộ text, không thêm số tự động
                    current_heading = {
                        "number": "",
                        "title": text,
                        "level": level,
                        "content": ""
                    }
                else:
                    # Tạo số thứ tự mới
                    if level == 1:
                        current_roman += 1
                        current_arabic = 0
                        current_decimal = [0, 0, 0]
                        number = f"{int_to_roman(current_roman)}"
                    elif level == 2:
                        current_arabic += 1
                        current_decimal = [0, 0, 0]
                        number = f"{current_arabic}."
                    elif level == 3:
                        current_decimal[0] += 1
                        current_decimal[1] = 0
                        current_decimal[2] = 0
                        number = f"{current_arabic}.{current_decimal[0]}."
                    elif level == 4:
                        current_decimal[1] += 1
                        current_decimal[2] = 0
                        number = f"{current_arabic}.{current_decimal[0]}.{current_decimal[1]}."
                    elif level == 5:
                        current_decimal[2] += 1
                        number = f"{current_arabic}.{current_decimal[0]}.{current_decimal[1]}.{current_decimal[2]}."
                    else:
                        number = ""

                    current_heading = {
                        "number": number,
                        "title": text,
                        "level": level,
                        "content": ""
                    }

            elif isinstance(block, Paragraph):
                if current_heading:
                    text = block.text.strip()
                    if text:
                        current_heading["content"] += text + "\n"

            elif isinstance(block, Table):
                if current_heading:
                    current_heading["content"] += extract_table_as_text(block) + "\n"

        if current_heading:
            results.append(current_heading)

        full_text = ""
        for h in results:
            heading_line = f"{h['number']} {h['title']}\n"
            content = h['content'].strip()
            full_text += heading_line + content + "\n\n"
        return full_text

def remove_markdown_code_block(text):
    return re.sub(r"```(?:python)?\n?|\n?```", "", text).strip()

def remove_special_characters(text):
    # Giữ lại chữ cái (a-z, A-Z) và số (0-9), loại bỏ ký tự đặc biệt
    cleaned_text = re.sub(r'[^a-zA-Z0-9\s]', '', text)
    return cleaned_text