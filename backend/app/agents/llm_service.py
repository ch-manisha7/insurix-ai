
from langchain_groq import ChatGroq
from app.config import settings


class LLMService:
    """
    Centralized Groq LLM service for Insurix AI agents.
    """

    def __init__(self):
        if not settings.groq_api_key:
            raise ValueError(
                "GROQ_API_KEY is missing. Add it to your .env file."
            )

        self.llm = ChatGroq(
            model=settings.groq_model,
            api_key=settings.groq_api_key,
            temperature=0,
            max_tokens=2048,
            max_retries=2,
            model_kwargs={
                "reasoning_effort": "low",
                "include_reasoning": False,
                "response_format": {"type": "json_object"},
            },
        )

    def generate(self, prompt: str) -> str:
        if not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        response = self.llm.invoke(prompt)

        print("\n========== GROQ RESPONSE DEBUG ==========")
        print("Model:", settings.groq_model)
        print("Response metadata:", response.response_metadata)
        print("Response length:", len(response.content))
        print("=========================================\n")

        content = response.content

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Groq returned an empty or invalid response.")

        return content.strip()
