"""Unit tests for the per-category reason generators in src.app.explanations."""

from src.app.explanation_templates import (
    META_MULTIPLE_THREATS_TEMPLATE,
    ROLE_GENERAL_TEMPLATE,
    ROLE_TEMPLATES,
)
from src.app.explanations import (
    _generate_meta_reasons,
    _generate_role_reasons,
    _generate_type_reasons,
)


class TestTypeReasons:
    def test_empty_and_missing_key(self):
        assert _generate_type_reasons({}) == []
        assert _generate_type_reasons({"weaknesses_covered": []}) == []

    def test_single_weakness_gives_one_reason_naming_type(self):
        reasons = _generate_type_reasons({"weaknesses_covered": ["Fire"]})
        assert len(reasons) == 1
        assert "Fire" in reasons[0]

    def test_two_or_three_weaknesses_one_reason_each(self):
        for types in (["Fire", "Ice"], ["Fire", "Ice", "Rock"]):
            reasons = _generate_type_reasons({"weaknesses_covered": types})
            assert len(reasons) == len(types)
            for t, reason in zip(types, reasons):
                assert t in reason

    def test_many_weaknesses_summarised_with_first_three(self):
        types = ["Fire", "Ice", "Rock", "Steel", "Ghost"]
        reasons = _generate_type_reasons({"weaknesses_covered": types})
        assert len(reasons) == 1
        assert "Fire, Ice, Rock, and more" in reasons[0]
        assert "Steel" not in reasons[0]


class TestMetaReasons:
    def test_empty_and_missing_key(self):
        assert _generate_meta_reasons({}) == []
        assert _generate_meta_reasons({"threats_handled": []}) == []

    def test_single_threat(self):
        reasons = _generate_meta_reasons({"threats_handled": ["Garchomp"]})
        assert len(reasons) == 1
        assert "Garchomp" in reasons[0]

    def test_two_threats_listed_together(self):
        reasons = _generate_meta_reasons({"threats_handled": ["Garchomp", "Kingambit"]})
        assert reasons == [
            META_MULTIPLE_THREATS_TEMPLATE.format(threats="Garchomp, Kingambit")
        ]

    def test_three_threats_use_oxford_and(self):
        reasons = _generate_meta_reasons(
            {"threats_handled": ["Garchomp", "Kingambit", "Gholdengo"]}
        )
        assert reasons == [
            META_MULTIPLE_THREATS_TEMPLATE.format(
                threats="Garchomp, Kingambit, and Gholdengo"
            )
        ]

    def test_many_threats_truncated_to_two_plus_others(self):
        reasons = _generate_meta_reasons(
            {"threats_handled": ["A", "B", "C", "D", "E"]}
        )
        assert reasons == [META_MULTIPLE_THREATS_TEMPLATE.format(threats="A, B, and others")]


class TestRoleReasons:
    def test_empty_and_missing_key(self):
        assert _generate_role_reasons({}) == []
        assert _generate_role_reasons({"roles_added": []}) == []

    def test_known_role_uses_its_templates(self):
        role = next(iter(ROLE_TEMPLATES))
        reasons = _generate_role_reasons({"roles_added": [role]})
        assert len(reasons) == 1
        assert reasons[0] in ROLE_TEMPLATES[role]

    def test_unknown_role_falls_back_to_general_template(self):
        reasons = _generate_role_reasons({"roles_added": ["Weather Setter"]})
        assert reasons == [ROLE_GENERAL_TEMPLATE.format(role_name="Weather Setter")]

    def test_one_reason_per_role_in_order(self):
        reasons = _generate_role_reasons({"roles_added": ["Weather Setter", "Tank"]})
        assert len(reasons) == 2
        assert "Weather Setter" in reasons[0]
