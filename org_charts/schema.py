"""Pydantic models for the extracted org chart tree."""

from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class PersonNode(BaseModel):
    """A single person in the org chart. ``children`` holds their direct reports,
    so a node's ``children`` already *is* that person's full reporting subtree."""

    name: str | None = None
    title: str | None = None
    is_gartner_client: bool | None = None
    raw_color: str | None = None
    notes: str | None = None
    children: list["PersonNode"] = Field(default_factory=list)

    @model_validator(mode="after")
    def _require_identity(self) -> "PersonNode":
        if not self.name and not self.title:
            raise ValueError("PersonNode must have at least a name or a title")
        return self


PersonNode.model_rebuild()


class LLMOrgChartPayload(BaseModel):
    """Exact shape instructed via the prompt; validated straight from chat_json()'s dict."""

    roots: list[PersonNode] = Field(default_factory=list)
    legend_detected: bool = False
    legend_raw_text: str | None = None

    @model_validator(mode="after")
    def _require_at_least_one_root(self) -> "LLMOrgChartPayload":
        if not self.roots:
            raise ValueError("Expected at least one root person in roots[]")
        return self


class OrgChartExtraction(LLMOrgChartPayload):
    """Final artifact written to disk: LLM content plus pipeline-stamped provenance."""

    source_image: str
    model: str
    extracted_at: str
