import pytest
from pydantic import ValidationError
from models import LeadCreate, LeadResponse
from datetime import datetime


def test_lead_create_valid():
    lead = LeadCreate(
        name="Ирина",
        contact="+799****0000",
        source="landing",
        comment="Хочу консультацию по тарифам"
    )
    assert lead.name == "Ирина"
    assert lead.contact == "+799****0000"
    assert lead.source == "landing"
    assert lead.comment == "Хочу консультацию по тарифам"


def test_lead_create_missing_contact():
    with pytest.raises(ValidationError) as exc_info:
        LeadCreate(name="Ирина", source="landing")
    errors = exc_info.value.errors()
    assert any(e['loc'] == ('contact',) for e in errors)


def test_lead_create_empty_contact():
    with pytest.raises(ValidationError) as exc_info:
        LeadCreate(name="Ирина", contact="", source="landing")
    errors = exc_info.value.errors()
    assert any('contact cannot be empty' in str(e.get('msg', '')) for e in errors)


def test_lead_create_empty_name():
    with pytest.raises(ValidationError) as exc_info:
        LeadCreate(name="", contact="+799****0000", source="landing")
    errors = exc_info.value.errors()
    assert any('name cannot be empty' in str(e.get('msg', '')) for e in errors)


def test_lead_create_empty_source():
    with pytest.raises(ValidationError) as exc_info:
        LeadCreate(name="Ирина", contact="+799****0000", source="")
    errors = exc_info.value.errors()
    assert any('source cannot be empty' in str(e.get('msg', '')) for e in errors)


def test_lead_create_whitespace_stripped():
    lead = LeadCreate(
        name="  Ирина  ",
        contact="  +799****0000  ",
        source="  landing  ",
        comment="  Хочу консультацию  "
    )
    assert lead.name == "Ирина"
    assert lead.contact == "+799****0000"
    assert lead.source == "landing"
    assert lead.comment == "Хочу консультацию"


def test_lead_create_optional_comment_none():
    lead = LeadCreate(name="Ирина", contact="+799****0000", source="landing")
    assert lead.comment is None


def test_lead_response_model():
    lead = LeadResponse(
        id=1,
        created_at=datetime(2025, 1, 15, 10, 30, 0),
        name="Ирина",
        contact="+799****0000",
        source="landing",
        comment="Хочу консультацию"
    )
    assert lead.id == 1
    assert lead.name == "Ирина"
    assert lead.contact == "+799****0000"
    assert lead.source == "landing"
    assert lead.comment == "Хочу консультацию"
    assert lead.created_at == datetime(2025, 1, 15, 10, 30, 0)


def test_lead_response_without_comment():
    lead = LeadResponse(
        id=2,
        created_at=datetime.now(),
        name="Петр",
        contact="+799****1111",
        source="referral"
    )
    assert lead.comment is None


def test_lead_create_max_lengths():
    lead = LeadCreate(
        name="A" * 255,
        contact="B" * 50,
        source="C" * 100,
        comment="D" * 2000
    )
    assert len(lead.name) == 255
    assert len(lead.contact) == 50
    assert len(lead.source) == 100
    assert len(lead.comment) == 2000


def test_lead_create_exceeds_max_lengths():
    with pytest.raises(ValidationError):
        LeadCreate(name="A" * 256, contact="+799****0000", source="landing")
    
    with pytest.raises(ValidationError):
        LeadCreate(name="Ирина", contact="B" * 51, source="landing")
    
    with pytest.raises(ValidationError):
        LeadCreate(name="Ирина", contact="+799****0000", source="C" * 101)
    
    with pytest.raises(ValidationError):
        LeadCreate(name="Ирина", contact="+799****0000", source="landing", comment="D" * 2001)