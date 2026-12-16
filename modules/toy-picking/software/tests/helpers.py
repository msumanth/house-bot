from toypick.models import Label, Observation, Texture


def toy(label=Label.BLOCK, size=(50, 50, 50), mass=80, patch=45, texture=Texture.SMOOTH, metal=None,
        pos=(1.0, 0.0, 0.025), **kw):
    return Observation(id=kw.pop("id", "t1"), label=label, confidence=kw.pop("confidence", 0.9),
                       position_m=pos, size_mm=size, mass_g_est=mass, flat_patch_mm=patch,
                       texture=texture, metal_detected=metal, **kw)
