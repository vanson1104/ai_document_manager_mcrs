from fastapi import APIRouter, Request, UploadFile, File, Form

from app.src.base.base_response import ResponseDataObject
from app.src.base.error_code import ErrorCode
from app.src.service.v1.document_service import DocumentService
from app.src.tools.check_file import validate_file_format, validate_file_size

document_service = DocumentService()
document_router = APIRouter()


@document_router.post('/documents')
async def create_document(
        request: Request,
            file: UploadFile = File(None)):
    if file is not None:
        _file_content = await file.read()
        filename = file.filename
        validate_file_format(filename)
        validate_file_size(_file_content)
    else:
        raise ErrorCode.FILE_UPLOAD_EXPECTED
    doc_id = await document_service.save_document(
        _file_content, filename
    )
    return ResponseDataObject().success(doc_id, path=request.url.path)


@document_router.put('/documents')
async def update_document(request: Request, file: UploadFile = File(None), document_id = Form("")):
    if file is not None:
        _file_content = await file.read()
        filename = file.filename
        validate_file_format(filename)
        validate_file_size(_file_content)
    else:
        raise ErrorCode.FILE_UPLOAD_EXPECTED
    update_document_response = await document_service.update_document(_file_content, filename, document_id)
    return ResponseDataObject().success(update_document_response, path=request.url.path)


@document_router.get('documents/{document_id}')
async def get_document(request: Request, document_id: str
                          ):
    get_doc = await document_service.get_document(document_id=document_id)
    return ResponseDataObject().success(get_doc, path=request.url.path)

@document_router.delete('documents/{document_id}')
async def delete_document(request: Request, document_id: str
                          ):
    get_doc = await document_service.delete_document(document_id=document_id)
    return ResponseDataObject().success(get_doc, path=request.url.path)

@document_router.get('documents')
async def get_all_document(request: Request, page: int, size:int, sort_query=None):
    get_doc = await document_service.get_all(page, size, sort_query)
    return ResponseDataObject().success(get_doc, path=request.url.path)