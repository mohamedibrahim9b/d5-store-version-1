"""One ZIP with the three connected halls, ready to copy into a Unity project. Needs Python and Pillow.
Usage:  python -m common.pipeline.tour        writes builds/tour/Three-Halls-Tour-Unity.zip
Takes the halls from builds/<hall>/*.zip, and the scripts and shaders from common/unity.
"""
import io
import zipfile

from PIL import Image

from . import core

HALLS, NAME = ("gallery", "sneakers", "kids"), "Three-Halls-Tour-Unity"


def smaller(png):
    """The same pixels in a tighter PNG. Keeps the ZIP under the 50 MB limit of the project check."""
    picture, packed = Image.open(io.BytesIO(png)), io.BytesIO()
    picture.save(packed, "PNG", optimize=True)
    again = Image.open(io.BytesIO(packed.getvalue()))
    same = again.mode == picture.mode and again.tobytes() == picture.tobytes()
    return packed.getvalue() if same and packed.tell() < len(png) else png


def run():
    out, builds, unity = {}, core.ROOT / "builds", core.COMMON / "unity"
    for hall in HALLS:
        source = next((builds / hall).glob("*-Unity.zip"))
        with zipfile.ZipFile(source) as z:
            for n in z.namelist():
                inside = n.split("/", 1)[1]
                if inside.startswith("Assets/") and not inside.endswith("/"):
                    out.setdefault(inside, z.read(n))
    for folder in ("Shaders", "Editor"):                       # the newest shared code, not the copy inside an older ZIP
        for p in (unity / folder).glob("*.*"):
            out["Assets/ShowroomCommon/%s/%s" % (folder, p.name)] = p.read_bytes()
    for p in sorted((unity / "Tour").rglob("*.*")):
        inside = p.relative_to(unity / "Tour").as_posix()
        out["README.md" if inside == "README.md" else "Assets/ShowroomTour/" + inside] = p.read_bytes()
    out = {inside: smaller(data) if inside.endswith(".png") else data for inside, data in out.items()}
    path = builds / "tour" / (NAME + ".zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for inside in sorted(out):
            z.writestr("%s/%s" % (NAME, inside), out[inside])
    print("tour: %s (%d files, %.0f MB)" % (path.relative_to(core.ROOT), len(out), path.stat().st_size / 1e6))


if __name__ == "__main__":
    run()
