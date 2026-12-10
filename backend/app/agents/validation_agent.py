
import json
import re

from app.agents.llm_service import LLMService
from app.models.schemas import (
    RequirementExtractionResult,
    ValidationIssue,
    ValidationReport,
)


class BusinessRuleValidationAgent:
    """
    Validates extracted insurance requirements.

    Identifies missing information, ambiguities,
    conflicting rules, dependencies, and boundary conditions.
    """

    BOUNDARY_PATTERNS = [
        (
            r"\b(below|under|less than)\s+(\d+(?:\.\d+)?)\s*"
            r"(years?|months?|days?)?\b",
            "strict_less_than",
        ),
        (
            r"\b(above|over|greater than)\s+(\d+(?:\.\d+)?)\s*"
            r"(years?|months?|days?)?\b",
            "strict_greater_than",
        ),
        (
            r"\b(at least|minimum of|no less than)\s+"
            r"(\d+(?:\.\d+)?)\s*(years?|months?|days?)?\b",
            "inclusive_minimum",
        ),
        (
            r"\b(at most|up to|maximum of|no more than)\s+"
            r"(\d+(?:\.\d+)?)\s*(years?|months?|days?)?\b",
            "inclusive_maximum",
        ),
    ]

    def __init__(self):
        self.llm_service = LLMService()

    @staticmethod
    def _normalize_text_entries(
        entries: list,
        field_name: str,
    ) -> list[str]:
        """
        Convert LLM-generated strings or objects into strings.

        Supported object formats:
        {
            "requirement_id": "...",
            "description": "..."
        }
        """

        normalized = []

        for item in entries:

            if isinstance(item, str):
                text = item.strip()

                if text:
                    normalized.append(text)

            elif isinstance(item, dict):

                description = (
                    item.get("description")
                    or item.get("details")
                    or item.get("message")
                    or item.get("reason")
                )

                requirement_id = item.get("requirement_id")

                if description:

                    description = str(description).strip()

                    if requirement_id:
                        text = (
                            f"Requirement {requirement_id}: "
                            f"{description}"
                        )
                    else:
                        text = description

                    normalized.append(text)

                else:
                    # Preserve the information even if Groq
                    # returns an unexpected object structure.
                    normalized.append(
                        json.dumps(item, ensure_ascii=False)
                    )

            else:
                raise ValueError(
                    f"Invalid entry in '{field_name}'. "
                    "Expected a string or object."
                )

        return normalized

    def validate(
        self,
        extraction_result: RequirementExtractionResult,
    ) -> ValidationReport:

        if not extraction_result.requirements:
            raise ValueError(
                "No requirements available for validation."
            )

        requirements = [
            requirement.model_dump(mode="json")
            for requirement in extraction_result.requirements
        ]

        requirements_json = json.dumps(
            requirements,
            indent=2,
        )

        prompt = f"""
You are a senior insurance business analyst
responsible for validating insurance requirements.

Analyze the extracted requirements below.

EXTRACTED REQUIREMENTS:

{requirements_json}

VALIDATION OBJECTIVES:

1. Identify missing mandatory business information.
2. Identify ambiguous or unclear requirements.
3. Identify contradictory requirements.
4. Identify dependencies between requirements.
5. Identify requirements that need human clarification.
6. Identify boundary conditions and comparison operators.

BOUNDARY CONDITION RULES:

Pay special attention to numerical conditions.

Examples:

- "Below 15 years" means strictly less than 15.
- "15 years or below" includes 15.
- "Above 10 years" means strictly greater than 10.
- "At least 10 years" includes 10.
- "Within 30 days" may need clarification about
  calendar days versus business days.

Never change the meaning of the original requirement.

For numerical conditions, explain whether the boundary
is inclusive or exclusive.

IMPORTANT BUSINESS RULES:

- Do not invent insurance policies or regulatory rules.
- Do not assume a deductible amount if it is missing.
- A missing value is not automatically a policy violation.
- Distinguish missing information from an actual conflict.
- Use original requirement IDs whenever applicable.
- Do not report an issue without explaining its reason.
- Do not classify a requirement as invalid simply because
  additional information would be useful.
- Do not invent conflicts or dependencies.

Return ONLY valid JSON in this exact structure:

{{
    "is_valid": false,
    "issues": [
        {{
            "requirement_id": "existing requirement ID or null",
            "issue_type": "missing_information",
            "description": "Explanation of the validation issue",
            "severity": "medium"
        }}
    ],
    "missing_information": [],
    "ambiguities": [],
    "conflicts": [],
    "dependencies": []
}}

The missing_information, ambiguities, conflicts,
and dependencies fields must contain strings.

ALLOWED SEVERITY VALUES:
- high
- medium
- low

ISSUE TYPE EXAMPLES:
- missing_information
- ambiguity
- conflict
- dependency
- clarification_required
- boundary_condition

If there are no unresolved issues, return an empty issues array.

Set is_valid to true only when there are no unresolved
validation issues requiring clarification.

Return JSON only without Markdown fences.
"""

        response = self.llm_service.generate(prompt)

        try:
            cleaned_response = response.strip()

            cleaned_response = re.sub(
                r"^```(?:json)?\s*|\s*```$",
                "",
                cleaned_response,
                flags=re.IGNORECASE,
            ).strip()

            data = json.loads(cleaned_response)

            if not isinstance(data, dict):
                raise ValueError(
                    "Validation response must be a JSON object."
                )

            list_fields = [
                "issues",
                "missing_information",
                "ambiguities",
                "conflicts",
                "dependencies",
            ]

            for field in list_fields:

                if field not in data:
                    data[field] = []

                if not isinstance(data[field], list):
                    raise ValueError(
                        f"'{field}' must be a list."
                    )

            if not isinstance(data.get("is_valid"), bool):
                raise ValueError(
                    "'is_valid' must be a boolean."
                )

            valid_requirement_ids = {
                requirement.id
                for requirement in extraction_result.requirements
            }

            # Normalize validation issues.
            validated_issues = []

            for original_item in data["issues"]:

                if not isinstance(original_item, dict):
                    raise ValueError(
                        "Each validation issue must be an object."
                    )

                item = dict(original_item)

                requirement_id = item.get("requirement_id")

                if requirement_id not in valid_requirement_ids:
                    item["requirement_id"] = None

                validated_issues.append(
                    ValidationIssue(**item)
                )

            # Normalize missing information, ambiguities,
            # and conflicts. Groq may return strings or objects.
            data["missing_information"] = (
                self._normalize_text_entries(
                    data["missing_information"],
                    "missing_information",
                )
            )

            data["ambiguities"] = (
                self._normalize_text_entries(
                    data["ambiguities"],
                    "ambiguities",
                )
            )

            data["conflicts"] = (
                self._normalize_text_entries(
                    data["conflicts"],
                    "conflicts",
                )
            )

            # Normalize dependencies.
            normalized_dependencies = []

            for dependency in data["dependencies"]:

                if isinstance(dependency, str):

                    if dependency.strip():
                        normalized_dependencies.append(
                            dependency.strip()
                        )

                elif isinstance(dependency, dict):

                    requirement_id = dependency.get(
                        "requirement_id",
                        "Unknown requirement",
                    )

                    depends_on = dependency.get(
                        "depends_on",
                        [],
                    )

                    if isinstance(depends_on, list):
                        dependency_text = (
                            f"Requirement {requirement_id} depends on: "
                            f"{', '.join(str(item) for item in depends_on)}"
                        )
                    else:
                        dependency_text = (
                            f"Requirement {requirement_id} depends on "
                            f"{depends_on}"
                        )

                    normalized_dependencies.append(
                        dependency_text
                    )

                else:
                    raise ValueError(
                        "Each dependency must be a string or object."
                    )

            data["dependencies"] = normalized_dependencies

            # Deterministic boundary-condition detection.
            existing_boundary_ids = {
                issue.requirement_id
                for issue in validated_issues
                if issue.issue_type == "boundary_condition"
            }

            for requirement in extraction_result.requirements:

                description = str(
                    getattr(requirement, "description", "")
                )

                source_quote = str(
                    getattr(requirement, "source_quote", "")
                )

                original_text = (
                    f"{description} {source_quote}"
                ).strip()

                for pattern, operator_type in self.BOUNDARY_PATTERNS:

                    match = re.search(
                        pattern,
                        original_text,
                        flags=re.IGNORECASE,
                    )

                    if not match:
                        continue

                    if requirement.id in existing_boundary_ids:
                        break

                    operator_descriptions = {
                        "strict_less_than": (
                            "The condition is exclusive: the value "
                            "must be strictly less than the threshold."
                        ),
                        "strict_greater_than": (
                            "The condition is exclusive: the value "
                            "must be strictly greater than the threshold."
                        ),
                        "inclusive_minimum": (
                            "The condition is inclusive: the threshold "
                            "value itself is allowed."
                        ),
                        "inclusive_maximum": (
                            "The condition is inclusive: the threshold "
                            "value itself is allowed."
                        ),
                    }

                    threshold = match.group(2)
                    unit = match.group(3) or ""

                    boundary_issue = ValidationIssue(
                        requirement_id=requirement.id,
                        issue_type="boundary_condition",
                        description=(
                            f"Detected numerical threshold {threshold} "
                            f"{unit}. {operator_descriptions[operator_type]} "
                            "The configuration implementation must "
                            "preserve this comparison operator."
                        ),
                        severity="low",
                    )

                    validated_issues.append(boundary_issue)

                    existing_boundary_ids.add(requirement.id)

                    break

            data["issues"] = validated_issues

            # Create the final validated report.
            report = ValidationReport(**data)

            return report

        except (json.JSONDecodeError, TypeError, ValueError) as exc:
            raise ValueError(
                "Business rule validation failed.\n"
                f"Reason: {exc}\n"
                f"Groq response:\n{response}"
            ) from exc
