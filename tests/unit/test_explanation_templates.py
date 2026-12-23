"""Tests for the layman explanation text templates."""

import string

import pytest

from src.app import explanation_templates as T
from src.data.pokedex import Pokedex
from src.features.roles import RoleDetector


def _fields(template: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(template) if name}


def test_type_templates_use_type_name_placeholder():
    for tpl in T.TYPE_OFFENSIVE_TEMPLATES + T.TYPE_DEFENSIVE_TEMPLATES:
        assert _fields(tpl) == {"type_name"}
        assert "Fire" in tpl.format(type_name="Fire")


def test_multiple_type_and_threat_templates_placeholders():
    assert _fields(T.TYPE_MULTIPLE_TEMPLATE) == {"types"}
    assert _fields(T.META_MULTIPLE_THREATS_TEMPLATE) == {"threats"}
    assert _fields(T.ROLE_GENERAL_TEMPLATE) == {"role_name"}
    for tpl in T.META_SINGLE_THREAT_TEMPLATES:
        assert _fields(tpl) == {"threat_name"}


def test_general_templates_have_no_placeholders():
    for tpl in (T.TYPE_GENERAL_TEMPLATE, T.META_GENERAL_TEMPLATE, T.ROLE_MULTIPLE_TEMPLATE):
        assert _fields(tpl) == set()


def test_template_lists_are_nonempty_strings():
    for group in (
        T.TYPE_OFFENSIVE_TEMPLATES,
        T.TYPE_DEFENSIVE_TEMPLATES,
        T.META_SINGLE_THREAT_TEMPLATES,
        *T.ROLE_TEMPLATES.values(),
    ):
        assert group
        assert all(isinstance(t, str) and t.strip() for t in group)


def test_role_templates_cover_every_user_facing_role_name():
    """Names returned by RoleDetector.get_roles_added must have specific templates."""
    dex = Pokedex()
    # Build a full team containing every detectable role, from an empty input team.
    mons = [dex.get(n) for n in ("Garchomp", "Corviknight", "Rillaboom", "Great Tusk")]
    added = RoleDetector.get_roles_added([], [m for m in mons if m])
    assert added, "expected at least one role to be detected"
    for name in added:
        assert name in T.ROLE_TEMPLATES, f"no explanation template for role {name!r}"


def test_section_headers_and_header_format():
    assert "{pokemon_list}" in T.EXPLANATION_HEADER
    assert "Charizard" in T.EXPLANATION_HEADER.format(pokemon_list="Charizard")
    for section in (T.SECTION_TYPE, T.SECTION_META, T.SECTION_ROLE):
        assert section.startswith("\n**") and section.endswith(":**\n")
