import os
import logging
import datetime
import azure.functions as func
from azure.ai.contentsafety import ContentSafetyClient
from azure.ai.contentsafety.models import AnalyzeTextOptions, AnalyzeImageOptions, ImageData
from azure.core.credentials import AzureKeyCredential
from azure.identity import DefaultAzureCredential
from azure.monitor.ingestion import LogsIngestionClient

app = func.FunctionApp()

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp"}
TEXT_EXTENSIONS = {".txt", ".csv", ".md"}


def get_content_safety_client():
    return ContentSafetyClient(
        os.environ["CONTENT_SAFETY_ENDPOINT"],
        AzureKeyCredential(os.environ["CONTENT_SAFETY_KEY"]),
    )


def get_ingestion_client():
    return LogsIngestionClient(
        endpoint=os.environ["DCE_ENDPOINT"],
        credential=DefaultAzureCredential(),
    )


def analyze_content(client, filename: str, data: bytes):
    ext = os.path.splitext(filename)[1].lower()

    if ext in IMAGE_EXTENSIONS:
        request = AnalyzeImageOptions(image=ImageData(content=data))
        response = client.analyze_image(request)
        file_type = "image"
    elif ext in TEXT_EXTENSIONS:
        text = data.decode("utf-8")
        request = AnalyzeTextOptions(text=text)
        response = client.analyze_text(request)
        file_type = "text"
    else:
        logging.warning(f"Unsupported file type: {ext}")
        return None, None

    categories = {item.category: item.severity for item in response.categories_analysis}
    return file_type, categories


def send_to_log_analytics(file_name, file_type, categories):
    dcr_rule_id = os.environ["DCR_RULE_ID"]
    dcr_stream_name = os.environ["DCR_STREAM_NAME"]

    hate = categories.get("Hate", 0)
    self_harm = categories.get("SelfHarm", 0)
    sexual = categories.get("Sexual", 0)
    violence = categories.get("Violence", 0)
    is_flagged = any(v > 0 for v in [hate, self_harm, sexual, violence])

    log_entry = {
        "TimeGenerated": datetime.datetime.utcnow().isoformat() + "Z",
        "FileName": file_name,
        "FileType": file_type,
        "Hate": hate,
        "SelfHarm": self_harm,
        "Sexual": sexual,
        "Violence": violence,
        "IsFlagged": is_flagged,
    }

    ingestion_client = get_ingestion_client()
    ingestion_client.upload(
        rule_id=dcr_rule_id,
        stream_name=dcr_stream_name,
        logs=[log_entry],
    )
    logging.info(f"Log sent: {log_entry}")


@app.blob_trigger(
    arg_name="blob",
    path="uploads/{name}",
    connection="AzureWebJobsStorage",
    source="EventGrid",
)
def content_safety_trigger(blob: func.InputStream):
    file_name = blob.name
    logging.info(f"Processing blob: {file_name}")

    data = blob.read()
    client = get_content_safety_client()
    file_type, categories = analyze_content(client, file_name, data)

    if categories is None:
        return

    logging.info(f"Result for {file_name}: {categories}")

    send_to_log_analytics(file_name, file_type, categories)
