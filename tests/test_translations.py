import string
import unittest

from translations import DEFAULT_LANGUAGE, LANGUAGES, TRANSLATIONS, translate


class TranslationTests(unittest.TestCase):
    def test_languages_have_the_same_nonempty_keys(self):
        self.assertIn(DEFAULT_LANGUAGE, LANGUAGES)
        expected = set(TRANSLATIONS[DEFAULT_LANGUAGE])
        self.assertTrue(expected)
        self.assertEqual(set(TRANSLATIONS), set(LANGUAGES))
        for language in LANGUAGES:
            with self.subTest(language=language):
                self.assertEqual(set(TRANSLATIONS[language]), expected)
                self.assertTrue(all(TRANSLATIONS[language].values()))

    def test_translation_rejects_missing_language_and_key(self):
        self.assertEqual(translate("es", "navigation.back"), "Volver")
        self.assertEqual(translate("en", "navigation.back"), "Back")
        with self.assertRaises(KeyError):
            translate("fr", "navigation.back")
        with self.assertRaises(KeyError):
            translate("en", "missing")

    def test_translations_use_the_same_format_fields(self):
        formatter = string.Formatter()
        for key in TRANSLATIONS["es"]:
            with self.subTest(key=key):
                fields = lambda value: {field for _, field, _, _ in formatter.parse(value) if field}
                self.assertEqual(fields(TRANSLATIONS["es"][key]), fields(TRANSLATIONS["en"][key]))


if __name__ == "__main__":
    unittest.main()
