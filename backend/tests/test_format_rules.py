import pytest
from pydantic import ValidationError as PydanticValidationError

from app.engines.document.rules import FontRule, ParagraphRule, RuleSet


def test_valid_ruleset():
    rs = RuleSet.model_validate({
        "name": "测试",
        "page": {"size": "A4", "margin_top_mm": 25},
        "styles": {"body": {"font": {"east_asia": "宋体", "size_pt": 12}, "paragraph": {"line_spacing_multiple": 1.5, "first_line_indent_chars": 2}}},
    })
    assert rs.styles["body"].font.size_pt == 12


def test_line_spacing_unit_conflict():
    with pytest.raises(PydanticValidationError):
        ParagraphRule(line_spacing_multiple=1.5, line_spacing_pt=20)


def test_indent_unit_conflict():
    with pytest.raises(PydanticValidationError):
        ParagraphRule(first_line_indent_chars=2, first_line_indent_pt=24)


def test_invalid_size():
    with pytest.raises(PydanticValidationError):
        FontRule(size_pt=-5)
    with pytest.raises(PydanticValidationError):
        FontRule(size_pt=0)


def test_invalid_target():
    with pytest.raises(PydanticValidationError):
        RuleSet(styles={"footer": {}})


def test_invalid_alignment():
    with pytest.raises(PydanticValidationError):
        ParagraphRule(alignment="middle")


def test_invalid_color():
    with pytest.raises(PydanticValidationError):
        FontRule(color="red")


def test_page_margin_bounds():
    with pytest.raises(PydanticValidationError):
        RuleSet(page={"margin_top_mm": 500})