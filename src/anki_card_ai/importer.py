import logging
from aqt import mw
from aqt.qt import QFileDialog
from aqt.qt import qconnect
from aqt.qt import QProgressDialog, QApplication
from PyQt6 import QtCore
import markdown

from .word_definition import WordDefinitionFetch

from .config_ui import SettingsDialog


class Importer:

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.word_define_fetch = WordDefinitionFetch()
    
    def add_deck_option(self, menu, did):
        act = menu.addAction("Import Words (AI)")
        if act:
            qconnect(
                act.triggered,
                lambda checked=False, did=did: self._show_config_dialog(did))

    def _show_config_dialog(self, did):
        dlg = SettingsDialog(lambda: self._on_import_words_to_deck(did))
        dlg.exec()

    def _on_import_words_to_deck(self, did):
        file_path, _ = QFileDialog.getOpenFileName(
            mw, "Select word list file", "",
            "Text Files (*.txt);;CSV Files (*.csv);;All Files (*)")

        if not file_path:
            return

        words = self._read_and_split(file_path)
        if words is None:
            return

        deck = mw.col.decks.get(did)
        if not deck:
            self.logger.error("Deck not found")
            return

        deck_name = deck["name"]

        model = mw.col.models.by_name("Basic")
        if not model:
            self.logger.error("Note type 'Basic' not found")
            return
        mw.col.models.set_current(model)

        def _on_task_done(future):
            self.logger.info("All words have been processed.")
            mw.reset()

        for word in words:
            if not word:
                continue
            query = f'deck:"{deck_name}" note:"Basic" Front:"{word}"'
            if mw.col.find_notes(query):
                continue
            self.logger.info(f"importing word: {word}")
            mw.taskman.run_in_background(
                lambda word=word: self._add_word_to_deck(word, model, did),
                on_done=_on_task_done)

    def _read_and_split(self, file_path):
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            split_content = [item.strip() for item in content.split(',')]
            split_content = list(dict.fromkeys(filter(None, split_content)))
            return split_content
        except FileNotFoundError:
            self.logger.error(f"cannot find file: {file_path}")
            return None
        except Exception as e:
            self.logger.error(f"error reading file {file_path}: {e}")
            return None

    def _add_word_to_deck(self, word, model, did):
        try:
            definition = self.word_define_fetch.word_definition_from_ai(word)
            note = mw.col.new_note(model)
            note["Front"] = word
            note["Back"] = f'<div style="text-align:left;">{markdown.markdown(definition)}</div>'
            mw.col.add_note(note, did)
            self.logger.info(f"import word successfully: {word}")
        except Exception as e:
            self.logger.error(f"failed to add word '{word}': {e}", exc_info=True)
