import pytest, json, tempfile, os
from extract.submit import validate_submission, ValidationError

def make_valid_bundle(product="vsphere", version="9.0", n_strings=200):
    bundle = {
        "_meta": {
            "vcf_version": version,
            "product": product,
            "extracted_at": "2026-06-15T10:00:00Z"
        }
    }
    for i in range(n_strings):
        bundle[f"key.{i}"] = f"English string {i}"
    return bundle

def test_valid_submission_passes():
    bundle = make_valid_bundle()
    errors = validate_submission(bundle, expected_version="9.0", expected_product="vsphere")
    assert errors == []

def test_missing_meta_fails():
    bundle = {"key1": "Hello"}
    with pytest.raises(ValidationError, match="_meta"):
        validate_submission(bundle, expected_version="9.0", expected_product="vsphere")

def test_wrong_version_fails():
    bundle = make_valid_bundle(version="8.0")
    with pytest.raises(ValidationError, match="version"):
        validate_submission(bundle, expected_version="9.0", expected_product="vsphere")

def test_wrong_product_fails():
    bundle = make_valid_bundle(product="nsx")
    with pytest.raises(ValidationError, match="product"):
        validate_submission(bundle, expected_version="9.0", expected_product="vsphere")

def test_too_few_strings_fails():
    bundle = make_valid_bundle(n_strings=5)
    with pytest.raises(ValidationError, match="少于"):
        validate_submission(bundle, expected_version="9.0", expected_product="vsphere")

def test_invalid_json_structure_fails():
    with pytest.raises(ValidationError):
        validate_submission("not a dict", expected_version="9.0", expected_product="vsphere")
