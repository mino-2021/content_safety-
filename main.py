import os
from dotenv import load_dotenv
from azure.ai.contentsafety import ContentSafetyClient
from azure.ai.contentsafety.models import AnalyzeTextOptions, AnalyzeImageOptions, ImageData
from azure.core.credentials import AzureKeyCredential

load_dotenv()

endpoint = os.environ["CONTENT_SAFETY_ENDPOINT"]
key = os.environ["CONTENT_SAFETY_KEY"]
client = ContentSafetyClient(endpoint, AzureKeyCredential(key))


def analyze_text(text: str):
    request = AnalyzeTextOptions(text=text)
    response = client.analyze_text(request)
    print(f"=== Text Analysis: {text!r} ===")
    for item in response.categories_analysis:
        print(f"  {item.category}: severity={item.severity}")
    print()
    return response


def analyze_image(filepath: str):
    with open(filepath, "rb") as f:
        request = AnalyzeImageOptions(image=ImageData(content=f.read()))
    response = client.analyze_image(request)
    print(f"=== Image Analysis: {filepath} ===")
    for item in response.categories_analysis:
        print(f"  {item.category}: severity={item.severity}")
    print()
    return response


if __name__ == "__main__":
    analyze_text("You are an idiot.")
    analyze_text("Hello, how are you today?")

    #Uncomment to test image analysis:
    analyze_image("sample.jpg")
