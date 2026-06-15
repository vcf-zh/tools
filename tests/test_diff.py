import pytest
from diff.version_diff import compute_delta, load_json_file
import json, tempfile, os

def test_compute_delta_new_keys():
    old = {"key1": "Hello", "key2": "World"}
    new = {"key1": "Hello", "key2": "World", "key3": "New"}
    delta = compute_delta(old, new)
    assert delta == {"key3": "New"}

def test_compute_delta_changed_keys():
    old = {"key1": "Hello", "key2": "World"}
    new = {"key1": "Hello Updated", "key2": "World"}
    delta = compute_delta(old, new)
    assert delta == {"key1": "Hello Updated"}

def test_compute_delta_empty_old():
    old = {}
    new = {"key1": "Hello", "key2": "World"}
    delta = compute_delta(old, new)
    assert delta == {"key1": "Hello", "key2": "World"}

def test_compute_delta_no_changes():
    old = {"key1": "Hello"}
    new = {"key1": "Hello"}
    delta = compute_delta(old, new)
    assert delta == {}

def test_load_json_file():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump({"a": "b"}, f)
        path = f.name
    try:
        result = load_json_file(path)
        assert result == {"a": "b"}
    finally:
        os.unlink(path)

def test_load_json_file_missing_returns_empty():
    result = load_json_file("/nonexistent/path.json")
    assert result == {}
