
import json
import re
import uuid
from typing import Any, Optional

from app.agents.llm_service import LLMService
from app.models.schemas import (
    RequirementExtractionResult,
    ValidationReport,
    ConfigurationRecommendation,
    RecommendationResult,
    ConfigurationOperator,
    ConfigurationDataType,
)


class ConfigurationRecommendationAgent:

    REQUIRED_CONFIGURATION_ITEMS = {
        "coverage.accidental_damage": (
            "Accidental damage coverage configuration."
        ),
        "eligibility.max_vehicle_age": (
            "Maximum eligible vehicle age."
        ),
        "exclusions.intentional_damage": (
            "Configuration for intentional damage exclusions."
        ),
        "claims.submission_period_days": (
            "Maximum number of days allowed for claim submission."
        ),
        "billing.payment_required_before_activation": (
            "Whether premium payment is required before activation."
        ),
        "deductible.amount": (
            "The policy deductible amount."
        ),
    }

    CONFIGURATION_TYPES = {
        "coverage.accidental_damage": ConfigurationDataType.BOOLEAN,
        "eligibility.max_vehicle_age": ConfigurationDataType.INTEGER,
        "exclusions.intentional_damage": ConfigurationDataType.BOOLEAN,
        "claims.submission_period_days": ConfigurationDataType.INTEGER,
        "billing.payment_required_before_activation": ConfigurationDataType.BOOLEAN,
        "deductible.amount": ConfigurationDataType.CURRENCY,
    }

    def __init__(self):
        self.llm_service = LLMService()

    @staticmethod
    def _clean_response(response: str) -> str:
        response = response.strip()

        response = re.sub(
            r"^```(?:json)?\s*",
            "",
            response,
            flags=re.IGNORECASE,
        )

        response = re.sub(
            r"\s*```$",
            "",
            response,
            flags=re.IGNORECASE,
        )

        return response.strip()

    @staticmethod
    def _recover_recommendations(response: str) -> list[dict]:
        match = re.search(
            r'"recommendations"\s*:\s*\[',
            response,
        )

        if not match:
            return []

        start = match.end()

        recommendations = []
        object_start = None
        depth = 0
        inside_string = False
        escaped = False

        for index in range(start, len(response)):

            char = response[index]

            if inside_string:

                if escaped:
                    escaped = False

                elif char == "\\":
                    escaped = True

                elif char == '"':
                    inside_string = False

                continue

            if char == '"':
                inside_string = True

            elif char == "{":

                if depth == 0:
                    object_start = index

                depth += 1

            elif char == "}":

                depth -= 1

                if depth == 0 and object_start is not None:

                    object_text = response[
                        object_start:index + 1
                    ]

                    try:
                        item = json.loads(object_text)

                        if isinstance(item, dict):
                            recommendations.append(item)

                    except json.JSONDecodeError:
                        pass

                    object_start = None

            elif char == "]" and depth == 0:
                break

        return recommendations

    @staticmethod
    def _extract_proposed_value(
        proposed_value: Any,
    ) -> Optional[str]:
        """
        Extract a usable scalar from an LLM response.

        Supports:
            15
            "15"
            {"value": 15, "inclusive": false}

        The comparison operator is determined separately
        from the original policy evidence.
        """

        if proposed_value is None:
            return None

        if isinstance(proposed_value, dict):

            if "value" not in proposed_value:
                return None

            proposed_value = proposed_value["value"]

        if proposed_value is None:
            return None

        if isinstance(proposed_value, (list, dict)):
            return None

        value = str(proposed_value).strip()

        return value if value else None

    @staticmethod
    def _detect_operator(
        configuration_item: str,
        evidence: list[str],
    ) -> Optional[ConfigurationOperator]:
        """
        Determine comparison operators from explicit policy wording.

        Do not guess an operator when the source is ambiguous.
        """

        if configuration_item != "eligibility.max_vehicle_age":
            return None

        combined_text = " ".join(evidence).lower()

        if re.search(
            r"\b(below|under|less than)\b",
            combined_text,
        ):
            return ConfigurationOperator.LESS_THAN

        if re.search(
            r"\b(at most|up to|maximum of|no more than)\b",
            combined_text,
        ):
            return ConfigurationOperator.LESS_THAN_OR_EQUAL

        if re.search(
            r"\b(above|over|greater than)\b",
            combined_text,
        ):
            return ConfigurationOperator.GREATER_THAN

        if re.search(
            r"\b(at least|minimum of|no less than)\b",
            combined_text,
        ):
            return ConfigurationOperator.GREATER_THAN_OR_EQUAL

        return None

    @staticmethod
    def _convert_value(
        proposed_value: Optional[str],
        data_type: ConfigurationDataType,
    ) -> Any:
        """
        Convert an LLM string value into a safely typed value.

        Return None when conversion is not reliable.
        """

        if proposed_value is None:
            return None

        value = str(proposed_value).strip()

        if not value:
            return None

        if data_type == ConfigurationDataType.BOOLEAN:

            normalized = value.lower()

            if normalized in {
                "true", "yes", "1", "covered", "excluded", "required"
            }:
                return True

            if normalized in {
                "false", "no", "0", "not covered", "included", "optional"
            }:
                return False

            return None

        if data_type == ConfigurationDataType.INTEGER:

            try:
                number = float(value.replace(",", ""))

                if number.is_integer():
                    return int(number)

            except (ValueError, TypeError):
                pass

            return None

        if data_type in {
            ConfigurationDataType.FLOAT,
            ConfigurationDataType.PERCENTAGE,
        }:

            try:
                cleaned = value.replace(",", "").replace("%", "")
                return float(cleaned)

            except (ValueError, TypeError):
                return None

        # Currency remains a string because the policy may not
        # specify a currency code or denomination.
        return value

    @classmethod
    def _normalize_recommendation(
        cls,
        item: dict,
        valid_requirement_ids: set,
    ) -> ConfigurationRecommendation:

        item = dict(item)

        configuration_item = item.get("configuration_item")

        if not configuration_item:
            raise ValueError(
                "A configuration_item is required."
            )

        configuration_item = str(
            configuration_item
        ).strip()

        requirement_id = item.get("requirement_id")

        if requirement_id not in valid_requirement_ids:
            requirement_id = None

        # Extract the actual scalar value before conversion.
        # This handles both normal values and structured LLM values.
        proposed_value = cls._extract_proposed_value(
            item.get("proposed_value")
        )

        evidence = item.get("evidence", [])

        if not isinstance(evidence, list):
            evidence = []

        source_references = item.get(
            "source_references",
            [],
        )

        if not isinstance(source_references, list):
            source_references = []

        evidence = [
            str(value)
            for value in evidence
            if value is not None
        ]

        source_references = [
            str(value)
            for value in source_references
            if value is not None
        ]

        requires_confirmation = item.get(
            "requires_business_confirmation"
        )

        if not isinstance(requires_confirmation, bool):
            requires_confirmation = True

        if proposed_value is None:
            requires_confirmation = True

        rationale = item.get("rationale")

        if not rationale:
            rationale = (
                "Additional business clarification is required."
            )
            requires_confirmation = True

        # Determine the expected data type.
        data_type = cls.CONFIGURATION_TYPES.get(
            configuration_item,
            ConfigurationDataType.STRING,
        )

        # Detect the comparison operator from original policy evidence.
        operator = cls._detect_operator(
            configuration_item,
            evidence,
        )

        # Convert the extracted scalar into its expected type.
        configuration_value = cls._convert_value(
            proposed_value,
            data_type,
        )

        # Eligibility values require an explicit comparison operator.
        if (
            configuration_item == "eligibility.max_vehicle_age"
            and operator is None
        ):
            requires_confirmation = True

        # A value requiring business confirmation must not
        # become an active typed configuration value.
        if requires_confirmation:
            configuration_value = None

        # Invalid conversions require business clarification.
        if (
            proposed_value is not None
            and configuration_value is None
            and not requires_confirmation
        ):
            requires_confirmation = True

            rationale += (
                " The proposed value could not be safely converted "
                "into the expected configuration data type."
            )

        return ConfigurationRecommendation(
            id=str(uuid.uuid4()),
            requirement_id=requirement_id,
            configuration_item=configuration_item,
            proposed_value=proposed_value,
            operator=operator,
            data_type=data_type,
            configuration_value=configuration_value,
            rationale=str(rationale),
            evidence=evidence,
            source_references=source_references,
            requires_business_confirmation=requires_confirmation,
        )

    def recommend(
        self,
        extraction_result: RequirementExtractionResult,
        validation_report: ValidationReport,
        evidence_chunks: list[dict[str, Any]],
    ) -> RecommendationResult:

        if not extraction_result.requirements:
            raise ValueError(
                "No extracted requirements available."
            )

        requirements = [
            requirement.model_dump(mode="json")
            for requirement in extraction_result.requirements
        ]

        validation_data = validation_report.model_dump(
            mode="json"
        )

        evidence_data = [
            {
                "source_reference": chunk.get(
                    "source_reference",
                    "Unknown source",
                ),
                "text": chunk.get("text", ""),
            }
            for chunk in evidence_chunks
        ]

        prompt = f"""
You are a senior insurance implementation consultant.

Generate structured insurance configuration recommendations.

REQUIREMENTS:
{json.dumps(requirements, indent=2)}

VALIDATION REPORT:
{json.dumps(validation_data, indent=2)}

POLICY EVIDENCE:
{json.dumps(evidence_data, indent=2)}

REQUIRED CONFIGURATION ITEMS:
{json.dumps(list(self.REQUIRED_CONFIGURATION_ITEMS.keys()), indent=2)}

RULES:

1. Include all six required configuration items.
2. Do not invent missing policy values.
3. Use null when a value is not specified.
4. Set requires_business_confirmation=true for null values.
5. Use only valid requirement IDs, otherwise null.
6. Use only evidence provided above.
7. Do not duplicate configuration items.
8. Keep rationales concise.
9. Preserve exclusive and inclusive numerical boundaries.
10. If claims timing is ambiguous, require business confirmation.
11. Do not invent comparison operators.
12. A value requiring business confirmation must not be treated
    as a finalized configuration value.
13. For numerical configuration values, return the numeric value
    directly as proposed_value, not as a nested object.

Return ONLY valid JSON.

FORMAT:
{{
  "summary": "Short summary",
  "recommendations": [
    {{
      "requirement_id": null,
      "configuration_item": "deductible.amount",
      "proposed_value": null,
      "rationale": "The deductible amount is not specified.",
      "evidence": [],
      "source_references": [],
      "requires_business_confirmation": true
    }}
  ]
}}
"""

        response = self.llm_service.generate(prompt)

        if not isinstance(response, str):
            raise ValueError(
                "Groq returned an unexpected response type."
            )

        cleaned_response = self._clean_response(response)

        data = None
        recovered = False

        try:
            data = json.loads(cleaned_response)

            if not isinstance(data, dict):
                raise ValueError(
                    "Recommendation response must be a JSON object."
                )

            recommendations = data.get("recommendations", [])

            if not isinstance(recommendations, list):
                raise ValueError(
                    "'recommendations' must be a list."
                )

        except json.JSONDecodeError:

            recovered = True

            recommendations = self._recover_recommendations(
                cleaned_response
            )

            data = {
                "summary": (
                    "Recommendations recovered from a partially "
                    "generated LLM response."
                ),
                "recommendations": recommendations,
            }

        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"Invalid configuration response: {exc}"
            ) from exc

        if not recommendations:
            raise ValueError(
                "No complete recommendations could be recovered "
                "from the Groq response. Please retry the request."
            )

        valid_requirement_ids = {
            requirement.id
            for requirement in extraction_result.requirements
        }

        validated_recommendations = []
        seen_configuration_items = set()

        for item in recommendations:

            if not isinstance(item, dict):
                continue

            configuration_item = item.get(
                "configuration_item"
            )

            if not configuration_item:
                continue

            configuration_item = str(
                configuration_item
            ).strip()

            if configuration_item in seen_configuration_items:
                continue

            recommendation = self._normalize_recommendation(
                item,
                valid_requirement_ids,
            )

            validated_recommendations.append(
                recommendation
            )

            seen_configuration_items.add(
                configuration_item
            )

        # Ensure all six required configuration items exist.
        for configuration_item, description in (
            self.REQUIRED_CONFIGURATION_ITEMS.items()
        ):

            if configuration_item in seen_configuration_items:
                continue

            data_type = self.CONFIGURATION_TYPES.get(
                configuration_item,
                ConfigurationDataType.STRING,
            )

            missing_recommendation = ConfigurationRecommendation(
                id=str(uuid.uuid4()),
                requirement_id=None,
                configuration_item=configuration_item,
                proposed_value=None,
                operator=None,
                data_type=data_type,
                configuration_value=None,
                rationale=(
                    f"{description} "
                    "This item was missing from the LLM response. "
                    "Business confirmation is required."
                ),
                evidence=[],
                source_references=[],
                requires_business_confirmation=True,
            )

            validated_recommendations.append(
                missing_recommendation
            )

            seen_configuration_items.add(configuration_item)

        summary = data.get(
            "summary",
            "Configuration recommendations generated.",
        )

        if recovered:
            summary += (
                " Some recommendations were recovered from a "
                "truncated LLM response; missing items were "
                "completed with safe null values."
            )

        return RecommendationResult(
            recommendations=validated_recommendations,
            summary=str(summary),
        )
