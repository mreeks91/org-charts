from org_charts.schema import PersonNode
from org_charts.tree import count_people, find_people, flatten


def _forest():
    return [
        PersonNode(
            name="Jane Smith",
            title="CEO",
            children=[
                PersonNode(
                    name="John Doe",
                    title="VP Sales",
                    is_gartner_client=True,
                    children=[
                        PersonNode(name="Alice Doe", title="AE", children=[]),
                    ],
                ),
                PersonNode(name="Bob Lee", title="VP Eng", children=[]),
            ],
        ),
        PersonNode(name="Co-CEO Two", title="CEO", children=[]),
    ]


def test_flatten_pre_order():
    names = [node.name for node in flatten(_forest())]
    assert names == ["Jane Smith", "John Doe", "Alice Doe", "Bob Lee", "Co-CEO Two"]


def test_count_people():
    assert count_people(_forest()) == 5


def test_find_people_case_insensitive_substring():
    matches = find_people(_forest(), "doe")
    assert {m.name for m in matches} == {"John Doe", "Alice Doe"}


def test_find_people_matched_node_children_is_full_subtree():
    matches = find_people(_forest(), "John Doe")
    assert len(matches) == 1
    assert matches[0].children[0].name == "Alice Doe"


def test_find_people_no_match_returns_empty_list():
    assert find_people(_forest(), "nonexistent") == []


def test_find_people_duplicate_names_at_different_levels():
    forest = [
        PersonNode(
            name="Sam",
            title="CEO",
            children=[PersonNode(name="Sam", title="Manager", children=[])],
        )
    ]
    matches = find_people(forest, "sam")
    assert len(matches) == 2
