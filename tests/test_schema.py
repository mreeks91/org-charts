import pytest
from pydantic import ValidationError

from org_charts.schema import LLMOrgChartPayload, OrgChartExtraction, PersonNode


def test_person_node_minimal_valid():
    node = PersonNode(name="Jane Smith")
    assert node.children == []
    assert node.is_gartner_client is None
    assert node.raw_color is None


def test_person_node_requires_name_or_title():
    with pytest.raises(ValidationError):
        PersonNode()


def test_person_node_title_only_is_valid():
    node = PersonNode(title="VP Sales (Open)")
    assert node.name is None


def test_person_node_multi_level_nesting():
    payload = {
        "roots": [
            {
                "name": "Jane Smith",
                "title": "CEO",
                "children": [
                    {
                        "name": "John Doe",
                        "title": "VP Sales",
                        "is_gartner_client": True,
                        "raw_color": "blue",
                        "children": [
                            {"name": "Alice", "title": "AE", "children": []},
                        ],
                    }
                ],
            }
        ],
        "legend_detected": True,
        "legend_raw_text": "Blue = Gartner Client",
    }

    validated = LLMOrgChartPayload.model_validate(payload)

    assert validated.roots[0].name == "Jane Smith"
    grandchild = validated.roots[0].children[0].children[0]
    assert grandchild.name == "Alice"


def test_llm_payload_multiple_roots():
    payload = LLMOrgChartPayload(
        roots=[PersonNode(name="CEO A"), PersonNode(name="CEO B")],
    )
    assert len(payload.roots) == 2


def test_llm_payload_empty_roots_raises():
    with pytest.raises(ValidationError):
        LLMOrgChartPayload(roots=[])


def test_tri_state_is_gartner_client_defaults_none():
    node = PersonNode(name="Jane Smith")
    assert node.is_gartner_client is None

    node_true = PersonNode(name="Jane Smith", is_gartner_client=True)
    assert node_true.is_gartner_client is True

    node_false = PersonNode(name="Jane Smith", is_gartner_client=False)
    assert node_false.is_gartner_client is False


def test_org_chart_extraction_requires_provenance_fields():
    with pytest.raises(ValidationError):
        OrgChartExtraction(roots=[PersonNode(name="Jane Smith")])


def test_org_chart_extraction_round_trip():
    extraction = OrgChartExtraction(
        roots=[PersonNode(name="Jane Smith", title="CEO")],
        legend_detected=False,
        legend_raw_text=None,
        source_image="chart.png",
        model="gpt-41",
        extracted_at="2026-07-15T00:00:00+00:00",
    )
    dumped = extraction.model_dump()
    restored = OrgChartExtraction.model_validate(dumped)
    assert restored == extraction
