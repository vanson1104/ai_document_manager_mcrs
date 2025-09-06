import asyncio
import base64
import json

import aiohttp
from decouple import config


class DocumentIntelligenceIntegration:
    def __init__(self, host=None, api_key=None):
        if host is None:
            host = config("DI_HOST", default="https://evoaichat.cognitiveservices.azure.com/")
        if api_key is None:
            api_key = config("DI_API_KEY", default="")
        self.layout_path = "/documentintelligence/documentModels/prebuilt-layout:analyze"
        self.get_result_path = (
            "/documentintelligence/documentModels/prebuilt-layout/analyzeResults/{request_id}"
        )
        self.host = host
        self.api_key = api_key
        self.api_version = "2024-11-30"

    async def get_layout(self, session, base64_img: str, api_version: str, timeout: int = 180):
        url = self.host + self.layout_path
        headers = {
            "Ocp-Apim-Subscription-Key": self.api_key,
            "Content-Type": "application/json",
        }
        params = {"api-version": api_version}
        payload = {"base64Source": base64_img}

        async with session.post(url, headers=headers, params=params, json=payload, timeout=timeout, ssl=False) as response:
            if response.status == 202:
                return response.headers.get("apim-request-id")
            else:
                text = await response.text()
                # raise ErrorCode.DOCUMENT_INTELLIGENCE_LAYOUT_INTEGRATION_ERROR
                raise Exception(f"Failed to get layout: {text}")

    async def get_result_from_request_id(self, session, request_id: str, api_version: str, timeout: int = 180):
        url = self.host + self.get_result_path.format(request_id=request_id)
        headers = {
            "Ocp-Apim-Subscription-Key": self.api_key,
        }
        params = {"api-version": api_version}

        for _ in range(5):
            async with session.get(url, headers=headers, params=params, timeout=timeout, ssl=False) as response:
                text = await response.text()
                try:
                    result = json.loads(text)
                except json.JSONDecodeError:
                    continue

                if response.status == 200 and result.get("status") == "succeeded":
                    return result.get("analyzeResult")
                elif result.get("status") == "running":
                    await asyncio.sleep(3)
                    continue

        # raise ErrorCode.DOCUMENT_INTELLIGENCE_GET_RESULT_INTEGRATION_ERROR
        raise Exception(f"Failed to get result: {text}")
    async def __call__(self, byte_img: bytes, api_version: str = None):
        if api_version is None:
            api_version = self.api_version

        base64_encoded = base64.b64encode(byte_img).decode("utf-8")

        async with aiohttp.ClientSession() as session:
            image_layout_id = await self.get_layout(session, base64_encoded, api_version)
            await asyncio.sleep(5)
            image_content = await self.get_result_from_request_id(session, image_layout_id, api_version)

        return image_content
