from app.main import _general_license_valid


def test_general_license_matches_exactly():
    assert _general_license_valid("valid-license-123", "valid-license-123")
    assert not _general_license_valid("wrong-license", "valid-license-123")
    assert not _general_license_valid("", "valid-license-123")
    assert not _general_license_valid("valid-license-123", "")
