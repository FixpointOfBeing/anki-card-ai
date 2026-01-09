from .importer import Importer
from aqt import gui_hooks
import logging


def init():
    if not logging.getLogger().handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )
    importer = Importer()
    gui_hooks.deck_browser_will_show_options_menu.append(
        importer.add_deck_option)


init()
