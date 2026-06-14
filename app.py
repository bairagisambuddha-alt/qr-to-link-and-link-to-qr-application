from flask import Flask, render_template, request
import qrcode
import cv2
import numpy as np
import base64
from io import BytesIO
from PIL import Image

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def index():
    qr_image = None
    extracted_link = None
    error = None
    active_tab = "link-to-qr"

    if request.method == "POST":

        # Link to QR
        if "generate_qr" in request.form:
            active_tab = "link-to-qr"
            link = request.form.get("link")

            if not link:
                error = "Please enter a valid link."
            else:
                qr = qrcode.QRCode(
                    version=1,
                    box_size=10,
                    border=4
                )
                qr.add_data(link)
                qr.make(fit=True)

                img = qr.make_image(fill_color="#0077ff", back_color="white")

                buffer = BytesIO()
                img.save(buffer, format="PNG")
                qr_image = base64.b64encode(buffer.getvalue()).decode("utf-8")

        # QR to Link
        elif "scan_qr" in request.form:
            active_tab = "qr-to-link"
            file = request.files.get("qr_file")

            if not file:
                error = "Please upload a QR image."
            else:
                try:
                    image = Image.open(file.stream).convert("RGB")
                    image_np = np.array(image)

                    detector = cv2.QRCodeDetector()
                    data, bbox, _ = detector.detectAndDecode(image_np)

                    if data:
                        extracted_link = data
                    else:
                        error = "No QR code found in the uploaded image."

                except Exception:
                    error = "Unable to read the uploaded image."

    return render_template(
        "index.html",
        qr_image=qr_image,
        extracted_link=extracted_link,
        error=error,
        active_tab=active_tab
    )


if __name__ == "__main__":
    app.run(debug=True)