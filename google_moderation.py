import os
from dotenv import load_dotenv
from google.cloud import language_v2

load_dotenv()

client = language_v2.LanguageServiceClient(
    client_options={"api_key": os.environ["GOOGLE_CLOUD_API_KEY"]}
)


def moderate_text(text: str):
    document = language_v2.Document(
        content=text,
        type_=language_v2.Document.Type.PLAIN_TEXT,
        language_code="ja",
    )
    request = language_v2.ModerateTextRequest(
        document=document,
        model_version=language_v2.ModerateTextRequest.ModelVersion.MODEL_VERSION_2,
    )
    response = client.moderate_text(request=request)
    print(f"=== Google Moderation: {text!r} ===")
    for category in response.moderation_categories:
        if category.confidence > 0.01:
            print(f"  {category.name}: confidence={category.confidence:.4f}")
    print()
    return response


if __name__ == "__main__":
    moderate_text("You are an idiot.")
    moderate_text("Hello, how are you today?")
