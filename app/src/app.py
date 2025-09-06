from fastapi import FastAPI, Request
from fastapi.openapi.docs import (
    get_swagger_ui_html
)
from fastapi_health import health
from fastapi.responses import JSONResponse
from starlette.staticfiles import StaticFiles

from app.src.base.error_code import AIException
from app.src.base.base_response import ResponseDataObject
from app.src.controller.v1.document_controller import document_router

app = FastAPI(docs_url=None, redoc_url=None)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - AI Service Swagger UI",
        oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
    )

def healthy_condition():
    return {"service": "online"}


def sick_condition():
    return True


app.add_api_route("/actuator/health", health([healthy_condition, sick_condition]))

# Global exception handler for AIException
@app.exception_handler(AIException)
async def ai_exception_handler(request: Request, exc: AIException):
    """
    Global exception handler để xử lý AIException và trả về đúng error code
    """
    response_data = ResponseDataObject().failure(
        error="ERROR",
        soa_error_desc=exc.soa_error_desc or "Internal Server Error",
        soa_error_code=exc.soa_error_code or str(exc.status),
        path=request.url.path,
        status=exc.status
    )
    return JSONResponse(
        status_code=exc.status,
        content=response_data.__dict__
    )

app.include_router(document_router, tags=["Document"], prefix="/ai-chatbot/v1.0")
