"""Photographs (chb.figlib.photo): a picture with its author and licence, labels at pixels, and a scale bar."""

from chb.figlib import FULL, figure, photo

CODE = "P1"


@figure("fig-photographs", size=(FULL, 2.9), panels=2, share=False, kind="photograph",
        alt="Left: rows of small spots on the surface of a gold crystal, with darker and lighter bands and two "
            "bright spots, one of them with a label. Right: a test card with a disc over a ruler, and a scale bar of "
            "20 mm that is as wide as the disc.")
def photographs(a, b):
    """A photograph comes from its record in photos/, with its author and licence under it. A label stands at a pixel of
    the file. The scale bar comes from two points of the record with a known distance. The right picture is a test card,
    drawn by a program, so that the eye can compare the bar with a ruler."""
    p = photo.show(a, photo.read("photos/gold-100"), width=5)
    p.label((310, 110), "bright spot", to=(-0.9, 0.5))
    a.caption = "atoms of gold"
    p = photo.show(b, photo.read("photos/test-card"), width=5, bar="20 mm", credit=False)
    p.label((300, 220), "disc")
    b.caption = "a test card"
