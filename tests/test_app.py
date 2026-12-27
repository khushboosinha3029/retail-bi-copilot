"""Streamlit UI smoke and interaction tests."""
import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest

APP=Path(__file__).resolve().parents[1]/"app.py"

class AppTests(unittest.TestCase):
    def test_pages_and_ask(self):
        app=AppTest.from_file(str(APP),default_timeout=90).run()
        self.assertFalse(app.exception, str(app.exception))
        self.assertEqual(app.title[0].value,"Executive overview")
        self.assertIn("Net sales",[m.label for m in app.metric])
        for page in ["Products & markets","Customers","Forecast","Ask Copilot","Data & methodology"]:
            app.radio[0].set_value(page).run()
            self.assertFalse(app.exception,f"{page}: {app.exception}")
            if page=="Ask Copilot":
                app.text_input[0].set_value("What is the top product?")
                app.button[0].click().run()
                self.assertFalse(app.exception,str(app.exception))
                self.assertTrue(any("ranked first" in str(x.value) for x in app.markdown))
        app.selectbox[0].set_value("Synthetic demo").run()
        self.assertFalse(app.exception,str(app.exception))

if __name__=="__main__":
    unittest.main()
