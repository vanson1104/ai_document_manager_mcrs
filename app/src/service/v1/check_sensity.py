import json
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

import fitz  # PyMuPDF for PDF processing

from app.src.dtos.v1.sensity_check_response import OutputResponse, SensitiveItem, AccessItem
from app.src.integration.azuregpt_integration import AzureOpenAIClient
from app.src.integration.di_integration import DocumentIntelligenceIntegration
from app.src.utils.document_utils import extract_headings_with_content_and_tables


class SensitiveDataType:
    """Định nghĩa các loại dữ liệu nhạy cảm"""

    # Nội bộ nhạy cảm
    INTERNAL_SENSITIVE = {
        'API_KEY': r'(?i)(api[_\s\-]?key|apikey)[\s:=]+[\w\-]{20,}',
        'SECRET_KEY': r'(?i)(secret[_\s\-]?key|secretkey)[\s:=]+[\w\-]{20,}',
        'ACCESS_TOKEN': r'(?i)(access[_\s\-]?token|accesstoken)[\s:=]+[\w\-]{20,}',
        'SESSION_TOKEN': r'(?i)(session[_\s\-]?token|sessiontoken)[\s:=]+[\w\-]{20,}',
        'PASSWORD': r'(?i)(password|passwd|pwd)[\s:=]+[\S]{8,}'
    }

    # Định danh nhạy cảm
    IDENTITY_SENSITIVE = {
        'EMAIL': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        'PHONE': r'(?:\+84|0084|0)[0-9]{9,10}',
        'CMND': r'\b\d{9}(?:\d{3})?\b',  # CMND 9 hoặc 12 số
        'PASSPORT': r'\b[A-Z][0-9]{7,8}\b',  # Hộ chiếu VN thường có format này
        'GPLX': r'\b\d{12}\b',  # Giấy phép lái xe 12 số
        'BIEN_SO_XE': r'\b\d{2}[A-Z]\d?[-\s]?\d{4,5}\b',  # Biển số xe VN
        'MST_CA_NHAN': r'\b\d{10}(?:\d{3})?\b',  # MST cá nhân 10 hoặc 13 số
        'MST_TO_CHUC': r'\b\d{10}(?:-\d{3})?\b',  # MST tổ chức
        'BHXH': r'\b\d{10}\b',  # Số BHXH 10 số
        'BHYT': r'\b[A-Z]{2}\d{1}\d{2}\d{10}\b',  # Số BHYT
        'SO_TAI_KHOAN': r'\b\d{9,20}\b',  # Số tài khoản ngân hàng
        'LUONG_THUONG': r'(?i)(lương|thưởng|salary|bonus)[\s:]+[\d,\.]+',
        'SO_THE': r'\b(?:\d{4}[\s\-]?){3,4}\b'  # Số thẻ (credit/debit)
    }


class SensitiveDataExtractor:
    """Main class for extracting sensitive data from documents"""

    def __init__(self,
                 di_host: str = "https://evoaichat.cognitiveservices.azure.com/",
                 di_api_key: str = "",
                 user_id: Optional[str] = None):
        """
        Initialize the extractor

        Args:
            di_host: Document Intelligence host URL
            di_api_key: Document Intelligence API key
            user_id: User ID for tracking
        """
        self.di_client = DocumentIntelligenceIntegration(di_host, di_api_key)
        self.llm_client = AzureOpenAIClient()
        self.user_id = user_id

    def _extract_text_from_pdf(self, file_content: bytes) -> Tuple[str, List[Dict]]:
        """Extract text and page info from PDF"""
        pdf_document = fitz.open(stream=file_content, filetype="pdf")
        full_text = ""
        page_info = []

        for page_num, page in enumerate(pdf_document, 1):
            page_text = page.get_text()
            full_text += f"\n--- Page {page_num} ---\n{page_text}"

            # Get page dimensions for position mapping
            rect = page.rect
            page_info.append({
                'page_number': page_num,
                'width': rect.width,
                'height': rect.height,
                'text': page_text
            })

        pdf_document.close()
        return full_text, page_info

    def _extract_text_from_docx(self, file_content: bytes) -> str:
        """Extract text from DOCX"""
        return extract_headings_with_content_and_tables(file_content)

    async def _extract_layout_with_di(self, file_content: bytes) -> Dict:
        """Extract layout using Document Intelligence"""
        try:
            layout_result = await self.di_client(file_content)
            return layout_result
        except Exception as e:
            print(f"Error extracting layout: {e}")
            return {}

    def _create_llm_prompt(self, text: str) -> str:
        """Create prompt for LLM to extract sensitive data"""
        prompt = f"""Phân tích văn bản sau và xác định TẤT CẢ thông tin nhạy cảm Và 1 đoạn văn bản tóm tắt thống kê số lượng bao nhiêu dữ liệu định danh nhạy cảm, bao nhiêu dữ liệu nội bộ nhạy cảm. 

- Phân loại thông tin thành 2 nhóm:

1. NỘI BỘ NHẠY CẢM:
   - API Key (bất kỳ chuỗi nào có dạng api_key, apikey, API-KEY,...)
   - Secret Key
   - Access Token
   - Session Token  
   - Password (mật khẩu)

2. ĐỊNH DANH NHẠY CẢM:
   - Email
   - Số điện thoại
   - Số CMND/CCCD
   - Số hộ chiếu
   - Số giấy phép lái xe
   - Biển số xe
   - Mã số thuế cá nhân
   - Mã số thuế tổ chức
   - Số bảo hiểm xã hội
   - Số bảo hiểm y tế
   - Số tài khoản ngân hàng
   - Thông tin lương thưởng
   - Số thẻ (credit/debit)

- Và 1 đoạn văn bản tóm tắt thống kê số lượng bao nhiêu dữ liệu định danh nhạy cảm, bao nhiêu dữ liệu nội bộ nhạy cảm. 
    Trong 2 phần đó, thống kê số lượng từng loại theo data_type.

Trả về kết quả dạng JSON với format:
{{
    "sensitive_items": [
        {{
            "category": "NỘI BỘ NHẠY CẢM" hoặc "ĐỊNH DANH NHẠY CẢM",
            "data_type": "loại dữ liệu cụ thể",
            "data_value": "giá trị tìm thấy",
            "context": "ngữ cảnh xung quanh (20 ký tự trước và sau)"
        }}
    ],
    "statistics": "Văn bản tóm tắt thống kê số lượng nội dung nhạy cảm phát hiện trong văn bản"
}}

VĂN BẢN CẦN PHÂN TÍCH:
{text[:10000]}  # Giới hạn để tránh token limit
"""
        return prompt

    def _extract_with_regex(self, text: str) -> List[Dict]:
        """Extract sensitive data using regex patterns"""
        results = []

        # Check internal sensitive data
        for data_type, pattern in SensitiveDataType.INTERNAL_SENSITIVE.items():
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                results.append({
                    'category': 'NỘI BỘ NHẠY CẢM',
                    'data_type': data_type,
                    'data_value': match.group(0),
                    'position': (match.start(), match.end())
                })

        # Check identity sensitive data
        for data_type, pattern in SensitiveDataType.IDENTITY_SENSITIVE.items():
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                results.append({
                    'category': 'ĐỊNH DANH NHẠY CẢM',
                    'data_type': data_type,
                    'data_value': match.group(0),
                    'position': (match.start(), match.end())
                })

        return results

    async def _extract_with_llm(self, text: str) -> Tuple[List[Dict], str]:
        """Extract sensitive data using LLM"""
        try:
            prompt = self._create_llm_prompt(text)
            messages = [
                {"role": "system",
                 "content": "Bạn là chuyên gia phân tích, xác định và tóm tắt thông tin nhạy cảm trong văn bản."},
                {"role": "user", "content": prompt}
            ]

            response = self.llm_client.chat(messages, temperature=0.1)
            print('-------------------')
            print('response', response)
            response_text = response.strip()
            if response_text.startswith('```'):
                response_text = re.sub(r'```(?:json)?\n?|\n?```', '', response_text)

            result = json.loads(response_text)
            sensitive_items = result.get('sensitive_items', [])
            statistics = result.get('statistics', '')
            return sensitive_items, statistics

        except Exception as e:
            print(f"Error extracting with LLM: {e}")
            return [], ""

    def _map_position_to_coordinates(self, position: int, layout_data: Dict, page_info: List[Dict]) -> Dict:
        """Map text position to page coordinates"""

        page_num = 1
        current_pos = 0

        for page in page_info:
            page_text_len = len(page['text'])
            if current_pos + page_text_len >= position:
                relative_pos = position - current_pos

                x1 = 50
                y1 = 50 + (relative_pos // 100) * 20
                x2 = 200
                y2 = y1 + 20

                return {
                    'page_number': page['page_number'],
                    'position': f"{x1},{y1},{x2},{y2}"
                }
            current_pos += page_text_len
            page_num += 1

        return {'page_number': 1, 'position': "0,0,0,0"}

    def _mask_sensitive_value(self, value: str, data_type: str) -> str:
        """Mask sensitive data for display"""
        if data_type == 'EMAIL':
            parts = value.split('@')
            if len(parts) == 2:
                masked = parts[0][:2] + '***' + '@' + parts[1]
                return masked
        elif data_type in ['PHONE', 'CMND', 'PASSPORT', 'SO_TAI_KHOAN']:
            if len(value) > 4:
                return value[:2] + '*' * (len(value) - 4) + value[-2:]
        elif data_type in ['API_KEY', 'SECRET_KEY', 'ACCESS_TOKEN', 'PASSWORD']:
            if len(value) > 6:
                return value[:3] + '*' * (len(value) - 6) + value[-3:]

        if len(value) > 4:
            return value[:2] + '*' * (len(value) - 4) + value[-2:]
        return '*' * len(value)

    async def process_document(self,
                               file_path: str,
                               file_content: bytes,
                               filename: str,
                               file_type: str = 'pdf') -> OutputResponse:
        """
        Main method to process document and extract sensitive data

        Args:
            file_path: Path where file is stored
            file_content: File content in bytes
            filename: Original filename
            file_type: Type of file ('pdf' or 'docx')

        Returns:
            Document result with sensitive data information
        """

        # result = {
        #     "_id": "",
        #     "user_id": self.user_id or "",
        #     "filename": filename,
        #     "file_path": file_path,
        #     "status": "processing",
        #     "uploaded_at": datetime.utcnow().isoformat() + 'Z',
        #     "scanned_at": None,
        #     "note": "",
        #     "sensitive_data": [],
        #     "access_list": []
        # }
        result = OutputResponse()

        try:

            if file_type.lower() == 'pdf':
                text, page_info = self._extract_text_from_pdf(file_content)
            else:
                text = self._extract_text_from_docx(file_content)
                page_info = [{'page_number': 1, 'text': text}]

            layout_data = await self._extract_layout_with_di(file_content)

            regex_results = self._extract_with_regex(text)
            llm_results, statistics = await self._extract_with_llm(text)

            # Combine and deduplicate results
            all_results = {}

            # Process regex results
            for item in regex_results:
                key = f"{item['data_type']}_{item['data_value']}"
                if key not in all_results:
                    position_info = self._map_position_to_coordinates(
                        item.get('position', [0])[0],
                        layout_data,
                        page_info
                    )
                    all_results[key] = {
                        'data_type': item['data_type'],
                        'data_value': self._mask_sensitive_value(item['data_value'], item['data_type']),
                        'original_value': item['data_value'],
                        'category': item['category'],
                        'page_number': position_info['page_number'],
                        'position': position_info['position'],
                        'detected_at': datetime.now(timezone.utc).isoformat()
                    }

            # Process LLM results
            for item in llm_results:
                key = f"{item['data_type']}_{item['data_value']}"
                if key not in all_results:
                    all_results[key] = {
                        'data_type': item['data_type'],
                        'data_value': self._mask_sensitive_value(item['data_value'], item['data_type']),
                        'original_value': item['data_value'],
                        'category': item['category'],
                        'page_number': 1,  # Default if not found
                        'position': "0,0,0,0",
                        'detected_at': datetime.now(timezone.utc).isoformat()
                    }

            # Convert to list and remove original values for security
            sensitive_items = []
            for item in all_results.values():
                sensitive_items.append(SensitiveItem(**item))

            # Update result
            result.sensitive_data = sensitive_items

            result.scanned_at = datetime.now(timezone.utc).isoformat()

            if sensitive_items:
                result.status = 'sensitive_detected'
                result.note = f"Phát hiện {len(sensitive_items)} nội dung nhạy cảm"
                result.statistics = statistics
            else:
                result.status = 'ready'
                result.note = "Không phát hiện thông tin nhạy cảm"
                result.statistics = ""

            # Add access list
            result.access_list = [AccessItem(**item) for item in result.access_list]

        except Exception as e:
            result.status = 'error'
            result.note = f"Lỗi khi xử lý: {str(e)}"
            print(f"Error processing document: {e}")

        return result


