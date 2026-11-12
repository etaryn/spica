# The room pipeline's test reel: she stands in her spot and watches the hologram, breathing and swaying. Nothing else, so the render time measured is the room's.
import clips as c


def motion(arm, frame, edit):
    return c.idle(arm, frame)
