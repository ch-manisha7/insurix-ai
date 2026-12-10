
import json
import re
import uuid
from typing import Any

from app.agents.llm_service import LLMService
from app.models.schemas import (
    Requirement,
    RequirementExtractionResult,
)


class RequirementExtractionAgent:
    """
    Extracts insurance requirements and missing business rules
    from retrieved policy evidence using Groq.
    """

    ALLOWED_CATEGORIES = {
        "coverage",
        "eligibility",
        "exclusion",
        "claims",
        "billing",
        "integration",
        "general",
    }

    ALLOWED_PRIORITIES = {
        "high",
        "medium",
        "low",
    }

    def __init__(self):
        self.llm_service = LLMService()

    def extract(
        self,
        evidence_chunks: list[dict[str, Any]],
    ) -> RequirementExtractionResult:

        if not evidence_chunks:
            raise ValueError("No insurance evidence provided.")

        # Prepare evidence for the LLM.
        evidence_text = "\n\n".join(
            (
                f"Source: {chunk.get('source_reference', 'Unknown')}\n"
                f"Evidence:\n{chunk.get('text', '')}"
            )
            for chunk in evidence_chunks
        )

        prompt = f"""
You are an expert insurance business analyst.

Analyze the following insurance policy evidence.

Extract:
1. Explicit insurance business requirements.
2. Missing or unspecified business rules.

POLICY EVIDENCE:

{evidence_text}

Return ONLY valid JSON in this format:

{{
    "requirements": [
        {{
            "description": "Clear business requirement",
            "category": "coverage",
            "priority": "high",
            "confidence": 0.95,
            "source_reference": "sample_policy.txt, Page 1",
            "source_quote": "Exact supporting text"
        }}
    ],
    "missing_rules": [
        {{
            "description": "Business rule not specified",
            "category": "general",
            "priority": "medium",
            "confidence": 0.95,
            "source_reference": "sample_policy.txt, Page 1",
            "source_quote": "Relevant evidence"
        }}
    ]
}}

STRICT RULES:

Allowed categories:
coverage, eligibility, exclusion, claims,
billing, integration, general.

Allowed priorities:
high, medium, low.

Additional instructions:
- Confidence must be between 0 and 1.
- Do not generate IDs.
- Never invent policy requirements.
- Preserve source references exactly.
- Source quotes must be taken from the supplied evidence.
- Use general for missing rules that do not fit another category.
- Separate explicit requirements from missing rules.
- Return an empty array if no missing rules exist.
- Return JSON only, without Markdown fences.
"""

        response = self.llm_service.generate(prompt)

        try:
            # Remove Markdown code fences if present.
            cleaned_response = response.strip()

            cleaned_response = re.sub(
                r"^```(?:json)?\s*|\s*```$",
                "",
                cleaned_response,
                flags=re.IGNORECASE,
            ).strip()

            data = json.loads(cleaned_response)

            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object.")

            raw_requirements = data.get("requirements", [])
            raw_missing_rules = data.get("missing_rules", [])

            if not isinstance(raw_requirements, list):
                raise ValueError("'requirements' must be a list.")

            if not isinstance(raw_missing_rules, list):
                raise ValueError("'missing_rules' must be a list.")

            def build_requirement(item: dict) -> Requirement:

                if not isinstance(item, dict):
                    raise ValueError(
                        "Each requirement must be a JSON object."
                    )

                item = item.copy()

                # Normalize category.
                category = str(
                    item.get("category", "general")
                ).lower().strip()

                if category == "other":
                    category = "general"

                if category not in self.ALLOWED_CATEGORIES:
                    category = "general"

                item["category"] = category

                # Normalize priority.
                priority = str(
                    item.get("priority", "medium")
                ).lower().strip()

                if priority not in self.ALLOWED_PRIORITIES:
                    priority = "medium"

                item["priority"] = priority

                # Generate unique ID in Python.
                item["id"] = str(uuid.uuid4())

                return Requirement(**item)

            # Build explicit requirements.
            requirements = [
                build_requirement(item)
                for item in raw_requirements
            ]

            # Build missing business rules.
            missing_rules = [
                build_requirement(item)
                for item in raw_missing_rules
            ]

            all_requirements = requirements + missing_rules
            return RequirementExtractionResult(
                requirements=all_requirements,
                extraction_summary=(
                    f"Extracted {len(requirements)} explicit requirements "
                    f"and identified {len(missing_rules)} missing business rules."
                ),
)

        except (json.JSONDecodeError, TypeError, ValueError) as exc:
            raise ValueError(
                "Requirement extraction failed.\n"
                f"Reason: {exc}\n"
                f"Groq response:\n{response}"
            ) from exc
