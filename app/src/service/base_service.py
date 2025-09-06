from decouple import config
from minio import Minio
from openai import AsyncOpenAI
from openai import OpenAI

from app.src.integration.di_integration import DocumentIntelligenceIntegration
from app.src.repository.v1.chatbot_config_repository import ChatbotConfigRepository
from app.src.repository.v1.chunk_repository import ChunkMongoRepository
from app.src.repository.v1.document_repository import DocumentRepository

document_repository = DocumentRepository()

# Chatbot config
chatbot_config_repository = ChatbotConfigRepository()

# OpenAI client
openai_client = OpenAI(api_key=config("OPENAI_API_KEY"))
openai_client_async = AsyncOpenAI(api_key=config("OPENAI_API_KEY"))

# MinIO client
minio_client = Minio(
    endpoint=config("MINIO_ENDPOINT"),
    access_key=config("MINIO_ACCESS_KEY"),
    secret_key=config("MINIO_SECRET_KEY"),
    secure=config("MINIO_SECURE").lower() == "true",
    region=config("MINIO_REGION") or None
)

# Document Intelligence
di_integration = DocumentIntelligenceIntegration(
    api_key=config("DI_API_KEY")
)
# chunk in mongodb
chunk_mongodb_repository = ChunkMongoRepository()


class BaseService:
    def __init__(self):
        self.openai_client = openai_client
        self.openai_client_async = openai_client_async
        self.minio_client = minio_client
        self.bucket = "ai-chatbot"
        self.di_integration = di_integration
        self.partition="chatbot"
        self.document_repository = document_repository
