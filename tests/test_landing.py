import unittest
from unittest.mock import MagicMock, call, patch

from modules.components import theme
from modules.landing import home


class LandingHeroTests(unittest.TestCase):
    def test_video_is_only_added_when_requested(self):
        streamlit = MagicMock()
        streamlit.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
        with patch.object(theme, "st", streamlit), patch.object(
            theme, "logo_data_uri", return_value="logo"
        ):
            theme.render_hero("Bienvenido", "Accede a tu panel.")
            auth_html = streamlit.markdown.call_args.args[0]
            streamlit.video.assert_not_called()
            theme.render_hero(
                "Conoce OPRIA", "Descubre la red.",
                video_url="https://youtu.be/PTXg3nBTNIQ",
                english_video_url="https://www.youtube.com/watch?v=HeUK4_riSgo",
            )
            landing_html = streamlit.markdown.call_args.args[0]

        self.assertIn("Bienvenido", auth_html)
        self.assertIn("Conoce OPRIA", landing_html)
        self.assertEqual(
            streamlit.video.call_args_list,
            [
                call("https://youtu.be/PTXg3nBTNIQ"),
                call("https://www.youtube.com/watch?v=HeUK4_riSgo"),
            ],
        )
        self.assertEqual(
            streamlit.caption.call_args_list,
            [call("Conoce OPRIA en español"), call("Conoce OPRIA en inglés")],
        )

    def test_landing_passes_the_video_to_the_hero(self):
        streamlit = MagicMock()
        streamlit.columns.return_value = [MagicMock() for _ in range(3)]
        with (
            patch.object(home, "st", streamlit),
            patch.object(home, "render_hero") as render_hero,
            patch.object(home, "render_showcase"),
            patch.object(home, "render_pdf_download"),
        ):
            home.render_landing()

        self.assertEqual(
            render_hero.call_args.kwargs["video_url"], "https://youtu.be/PTXg3nBTNIQ"
        )
        self.assertEqual(
            render_hero.call_args.kwargs["english_video_url"],
            "https://www.youtube.com/watch?v=HeUK4_riSgo",
        )


class LandingPdfTests(unittest.TestCase):
    def test_each_expander_downloads_its_matching_pdf(self):
        expected = {
            "Oportunidades": "Oportunidades_OPRIA_business_network.pdf",
            "Desafíos": "Desafíos_OPRIA_business_network.pdf",
            "Relaciones": "Relaciones_OPRIA_business_network.pdf",
            "Proyectos con OPRIA": "Proyectos_con_OPRIA_OPRIA_business_network.pdf",
            "Individual Member": "Individual_Member_OPRIA_business_network.pdf",
            "Business Partner": "Business_Partner_OPRIA_business_network.pdf",
            "Organization": "Organization_OPRIA_business_network.pdf",
        }
        streamlit = MagicMock()
        streamlit.columns.return_value = [MagicMock() for _ in range(3)]

        with (
            patch.object(home, "st", streamlit),
            patch.object(home, "render_hero"),
            patch.object(home, "render_showcase"),
        ):
            home.render_landing()

        self.assertEqual(streamlit.download_button.call_count, len(expected) * 2)
        self.assertEqual(
            streamlit.expander.call_args_list,
            [
                call(title, icon=f":material/{icon}:")
                for icon, title, _, _ in home.TOPICS
            ] + [call("Escaparate", icon=":material/storefront:")] + [
                call(title, icon=f":material/{icon}:")
                for icon, title, _, _ in home.ROLES
            ],
        )
        downloads = [
            (
                title,
                source_filename,
                download_filename,
                language,
                label,
            )
            for title, source_filename in expected.items()
            for language, download_filename, label in (
                (
                    "spanish",
                    source_filename,
                    "Descargar PDF en español",
                ),
                (
                    "english",
                    f"{source_filename[:-4]}_EN.pdf",
                    "Descargar PDF en inglés",
                ),
            )
        ]
        for actual, (_, source_filename, filename, language, label) in zip(
            streamlit.download_button.call_args_list,
            downloads,
        ):
            pdf = (home.PDFS_DIR / filename).read_bytes()
            self.assertTrue(pdf.startswith(b"%PDF-"))
            self.assertEqual(
                actual,
                call(
                    label=label,
                    data=pdf,
                    file_name=filename,
                    mime="application/pdf",
                    key=f"download_{source_filename}_{language}",
                ),
            )

    def test_missing_pdf_reports_error_without_rendering_download(self):
        streamlit = MagicMock()
        columns = [MagicMock(), MagicMock()]
        streamlit.columns.return_value = columns
        with patch.object(home, "st", streamlit), self.assertLogs(
            home.logger, level="ERROR"
        ) as logs:
            home.render_pdf_download("Oportunidades", "missing.pdf")

        self.assertEqual(len(logs.records), 2)
        self.assertTrue(all(column.error.called for column in columns))
        streamlit.download_button.assert_not_called()


if __name__ == "__main__":
    unittest.main()
