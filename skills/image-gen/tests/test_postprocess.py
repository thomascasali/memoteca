from PIL import Image

import postprocess


def test_flatten_alpha_removes_transparency():
    img = Image.new("RGBA", (10, 10), (0, 255, 0, 0))  # completamente trasparente
    flat = postprocess.flatten_alpha(img, background=(255, 0, 0))
    assert flat.mode == "RGB"
    assert flat.getpixel((5, 5)) == (255, 0, 0)


def test_flatten_alpha_noop_on_rgb():
    img = Image.new("RGB", (4, 4), (10, 20, 30))
    flat = postprocess.flatten_alpha(img)
    assert flat.mode == "RGB"
    assert flat.getpixel((0, 0)) == (10, 20, 30)


def test_resize_cover_produces_exact_dimensions():
    img = Image.new("RGB", (400, 200), (0, 0, 0))
    out = postprocess.resize_cover(img, 100, 100)
    assert out.size == (100, 100)


def test_resize_cover_portrait_target():
    img = Image.new("RGB", (300, 900), (1, 2, 3))
    out = postprocess.resize_cover(img, 90, 160)
    assert out.size == (90, 160)


def test_app_icon_set_ios_has_no_alpha_and_is_1024(tmp_path):
    src = tmp_path / "source.png"
    Image.new("RGBA", (500, 500), (10, 20, 30, 128)).save(src)
    out_dir = tmp_path / "icons"
    paths = postprocess.export_app_icon_set(src, out_dir)

    ios = Image.open(paths["ios_1024"])
    assert ios.size == (1024, 1024)
    assert ios.mode == "RGB"


def test_app_icon_set_android_is_432_and_keeps_alpha(tmp_path):
    src = tmp_path / "source.png"
    Image.new("RGBA", (500, 500), (10, 20, 30, 200)).save(src)
    out_dir = tmp_path / "icons"
    paths = postprocess.export_app_icon_set(src, out_dir)

    android = Image.open(paths["android_adaptive_432"])
    assert android.size == (432, 432)
    assert android.mode == "RGBA"
    # il contenuto deve stare dentro la safe zone del 66%, quindi gli angoli restano trasparenti
    assert android.getpixel((2, 2))[3] == 0


def test_convert_format_flattens_for_jpeg(tmp_path):
    src = tmp_path / "in.png"
    Image.new("RGBA", (10, 10), (5, 5, 5, 0)).save(src)
    dest = tmp_path / "out.jpg"
    postprocess.convert_format(src, dest)
    out_img = Image.open(dest)
    assert out_img.mode == "RGB"
