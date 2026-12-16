"""advkit.imagegen: the request it builds and the picture it reads back, with no network."""
import base64, io, json, os, tempfile, unittest
from PIL import Image
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import imagegen as G


def png_b64(color=(10, 200, 30), size=(8, 6)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


class ImageGenTest(unittest.TestCase):
    def test_body_has_prompt_then_refs_in_order(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a.png"), os.path.join(d, "b.webp")
            Image.new("RGB", (4, 4)).save(a)
            Image.new("RGB", (4, 4)).save(b)
            body = G.request_body("Paint it.", [a, b], aspect="16:9")
        parts = body["contents"][0]["parts"]
        self.assertEqual(parts[0], {"text": "Paint it."})
        self.assertEqual([p["inline_data"]["mime_type"] for p in parts[1:]], ["image/png", "image/webp"])
        self.assertEqual(body["generationConfig"]["imageConfig"], {"aspectRatio": "16:9"})

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            G.request_body("  ")
        with self.assertRaises(ValueError):
            G.request_body("x", aspect="7:3")
        with self.assertRaises(ValueError):
            G.request_body("x", ["notes.txt"])

    def test_saves_picture_and_logs(self):
        reply = {"candidates": [{"content": {"parts": [{"text": "Here."},
                 {"inlineData": {"mimeType": "image/png", "data": png_b64()}}]}, "finishReason": "STOP"}]}
        seen = {}
        def post(url, body):
            seen["url"] = url
            return reply
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "raw", "room.png")
            G.generate("A room.", out, model="gemini-2.5-flash-image", post=post)
            self.assertEqual(Image.open(out).size, (8, 6))
            log = [json.loads(l) for l in open(os.path.join(d, "raw", "imagegen-log.jsonl"))]
        self.assertTrue(seen["url"].endswith("/models/gemini-2.5-flash-image:generateContent"))
        self.assertEqual(log[0]["usd_est"], 0.039)
        self.assertEqual(log[0]["prompt"], "A room.")

    def test_refusal_raises_with_its_words(self):
        reply = {"candidates": [{"content": {"parts": [{"text": "I can't draw that."}]}, "finishReason": "STOP"}]}
        with self.assertRaises(G.ImageGenError) as e:
            G.picture_from(reply)
        self.assertIn("I can't draw that.", str(e.exception))
        with self.assertRaises(G.ImageGenError) as e:
            G.picture_from({"promptFeedback": {"blockReason": "SAFETY"}})
        self.assertIn("SAFETY", str(e.exception))

    def test_dry_run_calls_nothing(self):
        def post(url, body):
            raise AssertionError("posted")
        self.assertIsNone(G.generate("A room.", "x.png", dry_run=True, post=post))

    def test_image_models_filters_and_pages(self):
        pages = [{"models": [{"name": "models/gemini-2.5-flash-image", "supportedGenerationMethods": ["generateContent"]},
                             {"name": "models/gemini-2.5-flash", "supportedGenerationMethods": ["generateContent"]}],
                  "nextPageToken": "t"},
                 {"models": [{"name": "models/imagen-4.0", "supportedGenerationMethods": ["predict"]}]}]
        self.assertEqual(G.image_models(get=lambda url: pages.pop(0)), ["gemini-2.5-flash-image"])


if __name__ == "__main__":
    unittest.main()
