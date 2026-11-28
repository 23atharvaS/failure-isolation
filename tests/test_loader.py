import pytest

from failiso.config import ConfigError, load_config
from failiso.loader import load_tables


def test_reads_every_value_as_text(project):
    cfg = project({"a": {"rows": [{"id": "007", "note": ""}, {"id": "8", "note": "NA"}], "key": "id"}})
    df = load_tables(load_config(cfg))["a"]
    assert df["id"].tolist() == ["007", "8"]
    assert df["note"].tolist() == ["", "NA"]


def test_missing_file(project):
    cfg = project({"a": {"rows": [{"id": "1"}], "key": "id"}})
    (cfg.parent / "a.csv").unlink()
    with pytest.raises(ConfigError, match="file not found"):
        load_tables(load_config(cfg))


def test_rule_column_not_in_csv(project):
    cfg = project({"a": {"rows": [{"id": "1"}], "key": "id", "columns": {"email": {"required": True}}}})
    with pytest.raises(ConfigError, match=r"not in CSV: \['email'\]"):
        load_tables(load_config(cfg))


def test_key_and_link_columns_must_exist(project):
    cfg = project({
        "p": {"rows": [{"id": "1"}], "key": "pid"},
        "c": {"rows": [{"id": "1"}], "key": "id", "links": [{"column": "p_id", "to": "p"}]},
    })
    with pytest.raises(ConfigError, match=r"not in CSV: \['pid'\]"):
        load_tables(load_config(cfg))
