"""Generate the surface maps without producing a film texture atlas."""
from textures import D, paint, roughwood, surf
import frieze
import evergreen
import xuanzi


if __name__ == "__main__":
    surf()
    paint()
    roughwood()
    frieze.build()
    xuanzi.panel()
    evergreen.make(D / "spray.png")
