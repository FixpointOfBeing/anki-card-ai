import os
import logging
import requests

from .config import Config

class WordDefinitionFetch:

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.cfg = Config()

    def _system_prompt(self):
        return """
        You are a professional English teacher, specifically dedicated to explaining English words and phrases to native Chinese learners.
        Your tasks are:
        1. Provide a detailed definition of the word, including its part of speech, common usage, and classification of meanings.
        2. If the word has "lesser-known meanings," be sure to emphasize them.
        3. Provide at least three example sentences, covering different contexts such as spoken language, written language, and fixed collocations.
        4. Explain any cultural background or origin of idioms in the example sentences.
        5. Ensure the output is clear, well-organized, and suitable for native Chinese speakers.
        6. Use concise English explanations, but retain the English original for words, phrases, and example sentences.
        7. Avoid lengthy, irrelevant information and focus on high learning value.
        """

    def _user_prompt(self, word):
        return f"""
        Please provide a detailed explanation of the word: {word} for native Chinese learners.
        Requirements:
          List all common meanings.
          Emphasize any lesser-known meanings of common words.
          Provide at least three example sentences.
          Annotate cultural background knowledge or fixed collocation usage.
      """

    def word_definition_from_ai(self, word):
        if not word:
            raise ValueError("word cannot be empty")

        api_key = self.cfg.api_key
        url = self.cfg.get_model_provider().url
        model = self.cfg.model
        if not api_key:
            raise EnvironmentError(
                "API key is not set in the configuration.")
        try:
            url = url
            payload = {
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": self._system_prompt()
                    },
                    {
                        "role": "user",
                        "content": self._user_prompt(word)
                    },
                ],
            }
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }

            # retry configuration
            base_timeout = 40
            timeout_increment = 40
            max_retries = 3

            current_timeout = base_timeout
            for attempt in range(1, max_retries + 1):
                try:
                    self.logger.info(
                        f"Fetching definition for word '{word}', attempt {attempt}/{max_retries} with timeout={current_timeout}s."
                    )
                    resp = requests.post(url,
                                         json=payload,
                                         headers=headers,
                                         timeout=current_timeout)
                    resp.raise_for_status()

                    data = resp.json()
                    text = data["choices"][0]["message"]["content"].strip()
                    return text
                except requests.exceptions.Timeout as e:
                    self.logger.warning(
                        f"Timeout on attempt {attempt}/{max_retries} for word '{word}' with timeout={current_timeout}s. Retrying..."
                    )
                    if attempt == max_retries:
                        self.logger.error(f"All retries timed out for word '{word}'.")
                        raise
                    current_timeout += timeout_increment
                    continue
                except Exception as e:
                    self.logger.error(f"Error fetching definition for word '{word}': {e}")
                    raise
        except Exception as e:
            self.logger.error(f"Error fetching definition for word '{word}': {e}")
            raise
