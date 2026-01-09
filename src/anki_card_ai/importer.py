import logging
from aqt import mw
from aqt.qt import QFileDialog
from aqt.qt import qconnect
from aqt.qt import QProgressDialog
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
        dlg = None

        def start_import():
            self._on_import_words_to_deck(did,
                                          on_finished=lambda: dlg.accept())

        dlg = SettingsDialog(start_import)
        dlg.exec()

    def _progress_bar(self, deck_name, total):
        progress = QProgressDialog(mw)
        progress.setWindowTitle("Importing Words (AI)")
        progress.setLabelText(f"Importing words into deck «{deck_name}»")
        progress.setRange(0, total)
        progress.setValue(0)
        progress.setMinimumDuration(0)
        progress.setCancelButton(None)
        progress.setWindowModality(QtCore.Qt.WindowModality.ApplicationModal)
        progress.setMinimumWidth(420)

        progress.setStyleSheet("""
          QProgressBar {
            border: 1px solid #d0d0d0;
            border-radius: 6px;
            text-align: center;
            height: 18px;
           }
          QProgressBar::chunk {
            background-color: #2D8CFF;
            border-radius: 6px;
          }
        """)
        return progress

    def _on_import_words_to_deck(self, did, on_finished):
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

        total = len(words)
        if total == 0:
            return

        progress = self._progress_bar(deck_name, total)
        progress.show()

        mw.setEnabled(False)

        counter = {"done": 0}

        def _on_task_done(future):
            try:
                counter["done"] += 1
                progress.setValue(counter["done"])
                if counter["done"] >= total:
                    progress.close()
                    mw.setEnabled(True)
                    mw.reset()
                    try:
                        if on_finished:
                            on_finished()
                    except Exception as cb_e:
                        self.logger.error(
                            f"on_finished callback failed: {cb_e}",
                            exc_info=True)
                    self.logger.info("All words have been processed.")
            except Exception as e:
                self.logger.error(f"progress update failed: {e}",
                                  exc_info=True)

        for word in words:
            query = f'deck:"{deck_name}" note:"Basic" Front:"{word}"'
            if mw.col.find_notes(query):
                counter["done"] += 1
                progress.setValue(counter["done"])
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
            note["Back"] = self._markdown_to_html(definition)
            mw.col.add_note(note, did)
            self.logger.info(f"import word successfully: {word}")
        except Exception as e:
            self.logger.error(f"failed to add word '{word}': {e}",
                              exc_info=True)

    def _markdown_to_html(self, md_text):
        html_body = markdown.markdown(md_text, extensions=['tables'])
        html_body = html_body.replace(
            '<table>',
            '<table style="border-collapse: collapse; margin:10px 0;">'
        ).replace(
            '<th>',
            '<th style="border:1px solid #999; padding:8px; text-align:left;">'
        ).replace(
            '<td>',
            '<td style="border:1px solid #999; padding:8px; text-align:left;">'
        )

        return f'<div style="text-align: left;">{html_body}</div>'
