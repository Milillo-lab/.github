"""Test the new-town scaffolder (common.newtown) — Phase 6 generalization."""

from common.config import load_config
from common.newtown import scaffold_town


def test_scaffold_creates_valid_config_and_data_skeleton(tmp_path):
    out = tmp_path / "config" / "noci.yaml"
    path = scaffold_town(
        "Noci", istat="072032", bbox=[17.10, 40.78, 17.16, 40.82],
        out=out, region="Puglia", province="BA", root=tmp_path,
    )
    # Config parses + validates through the real loader.
    cfg = load_config(path)
    assert cfg.name == "Noci"
    assert cfg.istat_comune_code == "072032"
    assert cfg.bbox.as_list() == [17.10, 40.78, 17.16, 40.82]
    # Filesystem slug used for paths; display name kept human-readable.
    assert "network/nets/noci.v1.net.xml" == cfg.clean_net
    # Data skeleton created with tracked .gitkeep files.
    for sub in ("osm", "istat", "pums", "counts", "parking"):
        assert (tmp_path / "data" / "noci" / sub / ".gitkeep").exists()


def test_scaffold_validates_bbox(tmp_path):
    # An invalid bbox (min >= max) must be rejected by the loader at the end.
    import pytest

    from common.config import ConfigError

    with pytest.raises(ConfigError):
        scaffold_town(
            "Bad", istat="1", bbox=[17.2, 40.8, 17.1, 40.9],  # min_lon > max_lon
            out=tmp_path / "bad.yaml", root=tmp_path,
        )
