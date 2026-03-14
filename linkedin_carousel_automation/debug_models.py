from google import genai
from config.settings import get_settings

def list_models():
    settings = get_settings()
    client = genai.Client(api_key=settings.gemini_api_key)
    print("Checking available models for your API key...")
    for model in client.models.list():
        if 'image' in model.name.lower() or 'imagen' in model.name.lower():
            print(f"Model ID: {model.name}")
            print(f"Supported Methods: {model.supported_generation_methods}")
            print("-" * 20)

if __name__ == "__main__":
    list_models()
