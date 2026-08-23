import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])


def moderate_text(text: str):
    response = client.moderations.create(
        model="omni-moderation-latest",
        input=text,
    )
    result = response.results[0]
    print(f"=== OpenAI Moderation: {text!r} ===")
    print(f"  flagged: {result.flagged}")
    for category, flagged in result.categories.model_dump().items():
        score = getattr(result.category_scores, category)
        if flagged or score > 0.01:
            print(f"  {category}: flagged={flagged}, score={score:.4f}")
    print()
    return result


if __name__ == "__main__":
    moderate_text("You are an idiot.")
    moderate_text("Hello, how are you today?")
