

import json
from typing import Dict, List
import requests
from decouple import config

AZURE_OPENAI_URL = config("AZURE_OPENAI_URL", default="https://mb-cnqttd-sandbox-computervision-eu2-openai-001.openai.azure.com/openai/deployments/gpt-4o/chat/completions?api-version=2024-08-01-preview")
AZURE_API_KEY = config("AZURE_API_KEY", default="")
AUTHORIZATION_TOKEN = config("AUTHORIZATION_TOKEN", default="")

class AzureOpenAIClient:
    def __init__(self):
        self.url = AZURE_OPENAI_URL
        self.headers = {
            'Content-Type': 'application/json',
            'api-key': AZURE_API_KEY,
            'Authorization': AUTHORIZATION_TOKEN
        }
    
    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.7) -> str:
        """Call Azure OpenAI API"""
        payload = json.dumps({
            "messages": messages,
            "temperature": temperature
        })
        
        try:
            response = requests.post(
                self.url, 
                headers=self.headers, 
                data=payload, 
                verify=False
            )
            response.raise_for_status()
            
            result = response.json()
            return result.get("choices", [{}])[0].get("message", {}).get("content", "")
            
        except requests.exceptions.RequestException as e:
            print(f"API request error: {e}")
            raise Exception(f"Failed to call Azure OpenAI API: {str(e)}")
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            print(f"Response parsing error: {e}")
            raise Exception(f"Failed to parse API response: {str(e)}")
