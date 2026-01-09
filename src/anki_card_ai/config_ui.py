from aqt import mw
from aqt.qt import (QDialog, QVBoxLayout, QFormLayout, QComboBox, QLineEdit,
                    QPushButton, QLabel, QHBoxLayout)
from PyQt6 import QtCore
from aqt.utils import showInfo

from .config import Config, AllProvider


class SettingsDialog(QDialog):

    def __init__(self, import_action):
        super().__init__(mw)

        self.import_action = import_action
        self.cfg = Config()
        self.all_provider = AllProvider()

        self._ui()

    def _ui(self):
        super().__init__(mw)
        self.setWindowTitle("AI Settings")
        self.setMinimumWidth(420)

        main = QVBoxLayout(self)

        hint = QLabel("Configure AI provider and model")
        hint.setWordWrap(True)
        main.addWidget(hint)

        form = QFormLayout()
        form.setLabelAlignment(QtCore.Qt.AlignmentFlag.AlignLeft)

        self.provider_box = QComboBox()
        for provider in self.all_provider.providers:
            self.provider_box.addItem(provider.name)
        self.provider_box.setCurrentText(self.cfg.provider)
        self.provider_box.currentTextChanged.connect(self._update_model_list)

        self.model_box = QComboBox()
        self._update_model_list(self.cfg.provider)
        self.model_box.setCurrentText(self.cfg.model)

        self.api_key = QLineEdit(self.cfg.api_key)
        self.api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key.textChanged.connect(self._validate)

        self.provider_box.setMinimumWidth(260)
        self.model_box.setMinimumWidth(260)
        self.api_key.setMinimumWidth(260)

        form.addRow("API Provider:", self.provider_box)
        form.addRow("Model:", self.model_box)
        form.addRow("API Key:", self.api_key)

        main.addLayout(form)

        btns = QHBoxLayout()

        self.save = QPushButton("Save")
        self.save.clicked.connect(self._save)
        self.save.setEnabled(
            bool(self.cfg.api_key and self.cfg.api_key.strip()))

        self.impt = QPushButton("Import")
        self.impt.clicked.connect(self._import)
        self.impt.setEnabled(
            bool(self.cfg.api_key and self.cfg.api_key.strip()))

        btns.addWidget(self.save)
        btns.addStretch()
        btns.addWidget(self.impt)

        main.addLayout(btns)

    def _validate(self, text: str):
        self.save.setEnabled(bool(text and text.strip()))

    def _update_model_list(self, provider_name):
        self.model_box.clear()
        models_for_provider = self.all_provider.get_provider_by_name(
            provider_name).model_options
        for model in models_for_provider:
            self.model_box.addItem(model)

    def _import(self):
        self.import_action()

    def _save(self):
        api_key = self.api_key.text().strip()
        new_config = {
            "provider": self.provider_box.currentText(),
            "model": self.model_box.currentText(),
            "api_key": api_key
        }
        self.cfg.update(new_config)
        self.impt.setEnabled(
            bool(api_key and api_key.strip()))
        showInfo("Settings saved")
