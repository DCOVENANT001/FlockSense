"""One module per screen. ``RENDERERS`` maps each screen to its draw function."""

from flocksense.ui.views import birds, feed, home, size, weight
from flocksense.ui.words import View

RENDERERS = {
    View.HOME: home.render,
    View.WEIGHT: weight.render,
    View.SIZE: size.render,
    View.BIRDS: birds.render,
    View.FEED: feed.render,
}

__all__ = ["RENDERERS"]
