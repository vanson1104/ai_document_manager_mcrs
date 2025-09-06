class AIException(Exception):
    def __init__(self, error=None, soa_error_desc=None, soa_error_code=None, status=400, headers=None):
        self.status = status if status else 400
        self.soa_error_code = str(soa_error_code) if soa_error_code else str(self.status)
        self.soa_error_desc = soa_error_desc
        self.error = error
        self.headers = headers


class ErrorCode:
    ACCESS_DENY = AIException(status=403)
    MILVUS_CONNECT_ERROR = AIException(status=500, soa_error_desc="Lỗi kết nối đến Milvus!", soa_error_code='MV_0001')
    MILVUS_CREATE_INDEX_ERROR = AIException(status=500, soa_error_desc="Lỗi khởi tạo index!", soa_error_code='MV_0002')
    MILVUS_CREATE_PARTITION_ERROR = AIException(status=500, soa_error_desc="Lỗi khởi tạo partition!", soa_error_code='MV_0003')
    MILVUS_INSERT_ERROR = AIException(status=500, soa_error_desc="Lỗi chèn vector!", soa_error_code='MV_0004')
    MILVUS_DELETE_ERROR = AIException(status=500, soa_error_desc="Lỗi xoá vector!", soa_error_code='MV_0005')
    MILVUS_UPSERT_ERROR = AIException(status=500, soa_error_desc="Lỗi cập nhật vector!", soa_error_code='MV_0006')

    BUSINESS_CODE_NOT_FOUND = AIException()
    DATA_NOT_FOUND = AIException()

    MODEL_INFERENCE_ERROR = AIException(status=500, soa_error_desc="Lỗi infer mô hình", soa_error_code='AI_0007')
    DOCUMENT_INTELLIGENCE_LAYOUT_INTEGRATION_ERROR = AIException(status=500, soa_error_desc="Lỗi phân tích layout Document Intelligent", soa_error_code='AI_0008')
    DOCUMENT_INTELLIGENCE_GET_RESULT_INTEGRATION_ERROR = AIException(status=500, soa_error_desc="Lỗi lấy kết quả phân tích Document Intelligent", soa_error_code='AI_0009')

    CHATBOT_CODE_NOT_FOUND = AIException(status=401, soa_error_desc="Lỗi không tìm thấy chatbot", soa_error_code='AI_0001')
    FILE_UPLOAD_EXPECTED = AIException(status=401, soa_error_desc="Lỗi tải file", soa_error_code='AI_0002')
    DOCUMENT_NOT_FOUND = AIException(status=401, soa_error_desc="Tài liệu không tồn tại", soa_error_code='AI_0003')

    LLM_ANS_GEN_ERROR = AIException(status=401, soa_error_desc="Lỗi gọi mô hình LLM sinh câu trả lời!", soa_error_code='AI_0004')
    LLM_REWRITE_ERROR = AIException(status=401, soa_error_desc="Lỗi gọi mô hình LLM viết lại câu query!", soa_error_code='AI_0005')
    LLM_HYPO_GEN_ERROR = AIException(status=401, soa_error_desc="Lỗi gọi mô hình LLM sinh câu trả lời giả định!", soa_error_code='AI_0006')
    LLM_CHUNKING_ERROR = AIException(status=401, soa_error_desc="Lỗi gọi mô hình LLM chunking văn bản!", soa_error_code='AI_0007')
    UNSUPPORTED_FILE_FORMAT = AIException(status=400,
                                          soa_error_desc="Định dạng file không được hỗ trợ. Chỉ chấp nhận file PDF hoặc DOCX!",
                                          soa_error_code='FILE_0001')
    FILE_SIZE_EXCEEDED = AIException(status=400, soa_error_desc="Kích thước file vượt quá giới hạn cho phép (10MB)!",
                                     soa_error_code='FILE_0002')