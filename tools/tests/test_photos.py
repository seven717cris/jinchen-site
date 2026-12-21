"""Run with pytest tools/tests. No owner originals or published images are used."""
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageCms

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import photos


@pytest.fixture
def job(tmp_path, monkeypatch):
    Image.new("RGB", (80, 100), (40, 60, 80)).save(tmp_path / "input.png")
    entry = {"file": "input.png", "name": "part", "box": [0, 0, 80, 100], "widths": [40, 20]}
    config = {"source": tmp_path, "out": tmp_path / "out", "boxBasis": 100, "photos": [entry]}
    monkeypatch.setattr(photos, "CONFIG", config)
    return entry


def run(*args):
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sys, "argv", ["photos.py", *map(str, args)])
        photos.main()


def reject(capsys, *args):
    with pytest.raises(SystemExit) as error:
        run(*args)
    assert error.value.code == 1
    return capsys.readouterr().err


@pytest.mark.parametrize("field", ["box", "clean"])
@pytest.mark.parametrize("box", [[80, 0, 81, 20], [0, 100, 20, 101], [-1, 0, 10, 10],
                                 [0, 0, 82, 50], [5, 5, 5, 6], [3, 6, 4, 5]])
def test_invalid_boxes(job, capsys, field, box):
    job[field] = box if field == "box" else [box]
    message = reject(capsys, "--check")
    assert "part" in message and field in message


def test_rounding():
    assert photos.scale_box([0, 0, 81, 101], 1, (100, 80), "part") == [0, 0, 80, 100]
    with pytest.raises(ValueError):
        photos.scale_box([0, 0, 1, 10], 0.4, (40, 32), "part")


@pytest.mark.parametrize("value", [False, True, 0, -1, None, "100", float("inf"), float("nan")])
def test_invalid_override_never_falls_back(job, capsys, value):
    job["boxBasis"] = value
    message = reject(capsys, "--check")
    assert "part" in message and "boxBasis" in message


def test_bad_default_only_affects_entries_using_it(job, capsys):
    photos.CONFIG["boxBasis"] = 0
    photos.CONFIG["photos"].append(dict(job, name="explicit", boxBasis=100))
    message = reject(capsys, "--check")
    assert "photos[0]" in message and "boxBasis" in message
    assert "explicit" not in message


def test_optional_default_and_per_entry_scale(job, tmp_path, capsys):
    del photos.CONFIG["boxBasis"]
    assert "boxBasis" in reject(capsys, "--check")
    job.update(boxBasis=50, box=[0, 0, 40, 50])
    run("--check", "--out", tmp_path / "check")
    assert "scale 2.0000" in capsys.readouterr().out
    assert not (tmp_path / "check").exists()
    photos.CONFIG["boxBasis"] = 100
    photos.CONFIG["photos"].append(dict(job, name="other", boxBasis=25, box=[0, 0, 20, 25]))
    run("--check")
    assert "scale 4.0000" in capsys.readouterr().out


@pytest.mark.parametrize("widths", [[], None, "20", [40, 0], [-5], [True], [1.5], [40, 40]])
def test_invalid_widths(job, widths, tmp_path, capsys):
    job["widths"] = widths
    assert "widths" in reject(capsys, "--check")
    reject(capsys)
    assert not (tmp_path / "out").exists()


def test_duplicate_between_entries(job, capsys):
    photos.CONFIG["photos"].append(dict(job, name="PART"))
    assert "duplicate" in reject(capsys, "--check")


def test_zero_output_height(job, capsys):
    job.update(box=[0, 0, 80, 1], widths=[1])
    assert "height" in reject(capsys, "--check")


@pytest.mark.parametrize("args", [(), ("--check",)])
@pytest.mark.parametrize("clean", [
    [[1, 1, 9, 9]], [[1, 1, 9, 9, "light"]], [[1, 1, 9, 9, "ink"]],
    [[1, 1, 9, 9, "fill"]], [[0, 1, 10, 9, "fillv"]], [[1, 0, 9, 10, "fillh"]],
    [[0, 2, 1, 7, "fill"]], [[1, 0, 4, 5, "fillv"]], [[1, 95, 4, 100, "fillv"]],
    [[0, 1, 4, 5, "fillh"]], [[75, 1, 80, 5, "fillh"]], [], None,
])
def test_clean_rejected_before_reading_any_original(job, tmp_path, capsys, monkeypatch, args, clean):
    photos.CONFIG["photos"].append(dict(job, name="second", clean=clean))
    monkeypatch.setattr(photos, "load", lambda path: pytest.fail("read an original before validation"))
    message = reject(capsys, *args)
    assert "photos[1]" in message and "second" in message and "clean" in message
    assert "业主规定只裁剪，不涂抹（AGENTS.md 5c）" in message
    assert not (tmp_path / "out").exists()


def test_global_clean_is_also_rejected(job, capsys):
    photos.CONFIG["clean"] = [[1, 1, 9, 9]]
    assert "业主规定只裁剪，不涂抹（AGENTS.md 5c）" in reject(capsys, "--check")



def test_failed_originals_reported_together_before_export(job, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(photos, "HEIF", True)
    (tmp_path / "bad.heic").write_bytes(b"not an image")
    Image.new("RGB", (80, 100)).save(tmp_path / "profile.png", icc_profile=b"bad profile")
    for name in ["bad.heic", "profile.png"]:
        photos.CONFIG["photos"].append(dict(job, file=name, name=Path(name).stem))
    message = reject(capsys)
    assert "bad.heic" in message and "decode" in message
    assert "profile.png" in message and "ICC" in message
    assert not (tmp_path / "out").exists()


def test_heic_plugin_missing(job, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(photos, "HEIF", False)
    job["file"] = "missing.heic"
    (tmp_path / job["file"]).touch()
    assert "pillow-heif" in reject(capsys, "--check")


def test_icc_transform_failure_has_stage_and_filename(job, tmp_path, capsys, monkeypatch):
    def fail_conversion(*args, **kwargs):
        raise ImageCms.PyCMSError("synthetic conversion error")

    profile = ImageCms.ImageCmsProfile(photos.SRGB).tobytes()
    Image.new("RGB", (80, 100)).save(tmp_path / "input.png", icc_profile=profile)
    monkeypatch.setattr(ImageCms, "profileToProfile", fail_conversion)
    message = reject(capsys)
    assert "input.png" in message and "ICC conversion" in message
    assert not (tmp_path / "out").exists()


def test_metadata_orientation_and_custom_output(job, tmp_path, capsys):
    run("--check")
    log = capsys.readouterr().out
    assert "input.png" in log and "sRGB" in log
    exif = Image.Exif()
    exif[274] = 6
    exif[34853] = {1: "N", 2: (10, 20, 30)}
    profile = ImageCms.ImageCmsProfile(photos.SRGB).tobytes()
    job["file"] = "tagged.jpg"
    original = tmp_path / job["file"]
    Image.new("RGB", (100, 80), (40, 60, 80)).save(original, exif=exif, icc_profile=profile, xmp=b"GPS")
    with Image.open(original) as image:
        assert image.getexif().get_ifd(34853) and image.info["xmp"] and image.info["icc_profile"]
    out = tmp_path / "elsewhere"
    run("--out", out)
    assert not (tmp_path / "out").exists()
    for width in job["widths"]:
        with Image.open(out / f"part-{width}.webp") as image:
            assert image.size == (width, width * 5 // 4)
            assert not image.getexif()
            assert not {"exif", "icc_profile", "xmp"} & image.info.keys()


def test_failed_second_save_preserves_existing_files(job, tmp_path, monkeypatch, capsys):
    out = tmp_path / "out"
    out.mkdir()
    old = out / "part-40.webp"
    old.write_bytes(b"old")
    save = Image.Image.save

    def fail_second(image, path, *args, **kwargs):
        if image.width == 20:
            raise OSError("synthetic write error")
        return save(image, path, *args, **kwargs)

    monkeypatch.setattr(Image.Image, "save", fail_second)
    assert "synthetic write error" in reject(capsys)
    assert old.read_bytes() == b"old"
    assert list(out.iterdir()) == [old]


def test_replace_failure_rolls_back_both_new_and_existing_outputs(job, tmp_path, monkeypatch, capsys):
    out = tmp_path / "out"
    out.mkdir()
    old = out / "part-40.webp"
    old.write_bytes(b"old")
    job["widths"] = [40, 20, 10]
    replace = Path.replace

    def fail_last(path, target):
        if target == out / "part-10.webp":
            raise PermissionError("destination in use")
        return replace(path, target)

    monkeypatch.setattr(Path, "replace", fail_last)
    assert "destination in use" in reject(capsys)
    assert old.read_bytes() == b"old"
    assert list(out.iterdir()) == [old]


def test_stage_outside_public_on_same_volume(job, tmp_path, monkeypatch):
    monkeypatch.setattr(photos, "ROOT", tmp_path)
    out = tmp_path / "public/images/factory"
    save = Image.Image.save

    def inspect(image, path, *args, **kwargs):
        assert not path.is_relative_to(tmp_path / "public")
        assert path.parent.stat().st_dev == out.stat().st_dev
        return save(image, path, *args, **kwargs)

    monkeypatch.setattr(Image.Image, "save", inspect)
    run("--out", out)
    assert len(list(out.glob("*.webp"))) == 2


def test_check_warns_only_for_orphan_webp_in_selected_output(job, tmp_path, capsys):
    out = tmp_path / "other"
    out.mkdir()
    for name in ["part-40.webp", "old.WEBP", "keep.txt"]:
        (out / name).touch()
    run("--check", "--out", out)
    warning = capsys.readouterr().err
    assert "old.WEBP" in warning and "orphan" in warning
    assert "part-40.webp" not in warning and "keep.txt" not in warning
    assert len(list(out.iterdir())) == 3
