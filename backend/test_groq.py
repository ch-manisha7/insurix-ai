
from app.agents.llm_service import LLMService

llm_service = LLMService()

response = llm_service.generate(
    "You are an insurance assistant. "
    "Explain in one sentence why policy requirements "
    "must be validated before implementation."
)

print("\nGroq response:")
print(response)
