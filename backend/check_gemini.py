import io
import logging
import sys

from PIL import Image, ImageDraw

from . import detective, vision

def main():
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    print("Checking live Gemini chat...", flush=True)
    reply = detective.talk("I misplaced a fictional blue bottle at the library.", {})
    if reply["source"] != "Gemini":
        print("Gemini text check failed.")
        return 1
    print("Gemini text check passed.")

    print("Checking live Gemini image analysis...", flush=True)
    image = Image.new("RGB", (192, 192), "white")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((62, 45, 130, 165), radius=16, fill="royalblue")
    draw.rectangle((78, 29, 114, 49), fill="gray")
    output = io.BytesIO()
    image.save(output, "JPEG")
    if not vision.analyze(output.getvalue()):
        print("Gemini image check failed.")
        return 1
    print("Gemini image check passed.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
