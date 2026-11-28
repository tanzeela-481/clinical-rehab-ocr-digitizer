import gradio as gr
import cv2
import numpy as np
import easyocr
import re
from PIL import Image, ImageDraw, ImageFont

# Initialize EasyOCR reader
reader = easyocr.Reader(['en'], gpu=False)

# Standard normal ROM reference benchmarks (in degrees)
NORMAL_ROM = {
    "shoulder flexion": 180,
    "shoulder abduction": 180,
    "elbow flexion": 150,
    "hip flexion": 120,
    "knee flexion": 135,
    "ankle dorsiflexion": 20
}

def ensure_sample_image(filename="sample_rehab_sheet.png"):
    width, height = 850, 1100
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()

    draw.rectangle([30, 30, width - 30, height - 30], outline="black", width=3)
    draw.text((50, 50), "CLINICAL REHABILITATION & GAIT / ROM ASSESSMENT SHEET", fill="black", font=font)
    draw.line([30, 80, width - 30, 80], fill="black", width=2)

    lines = [
        "Patient Name: Ahmed Raza",
        "Patient ID: PT-2026-104",
        "Diagnosis: Post-Stroke Right Hemiparesis",
        "-------------------------------------------------------------------------",
        "RANGE OF MOTION (ROM) ASSESSMENT:",
        "Shoulder Flexion: 115 deg",
        "Shoulder Abduction: 95 deg",
        "Elbow Flexion: 130 deg",
        "Hip Flexion: 85 deg",
        "Knee Flexion: 105 deg",
        "Ankle Dorsiflexion: 8 deg",
        "-------------------------------------------------------------------------",
        "MANUAL MUSCLE TESTING (MMT) & GAIT PARAMETERS:",
        "Quadriceps Strength: 3/5",
        "Hamstrings Strength: 4/5",
        "Ankle Dorsiflexors: 2/5",
        "Gait Pattern: Circumduction Gait with Foot Drop",
        "Assistive Device: Quad Cane",
        "Therapist Remarks: Focus on ankle pumping and active-assisted ROM"
    ]

    y_pos = 110
    for line in lines:
        draw.text((50, y_pos), line, fill="black", font=font)
        y_pos += 42

    img.save(filename)
    return filename

# Generate sample image on startup so it is ready for one-click demo
SAMPLE_PATH = ensure_sample_image()

def digitize_rehab_sheet(input_image):
    if input_image is None:
        return None, {"error": "Please upload or select a clinical assessment sheet."}

    # Convert RGB numpy array from Gradio to OpenCV BGR and preprocess
    img_bgr = cv2.cvtColor(input_image, cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    scaled = cv2.resize(gray, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
    denoised = cv2.fastNlMeansDenoising(scaled, None, 10, 7, 21)

    # Run OCR with bounding boxes to visualize detected text on the image
    ocr_detections = reader.readtext(denoised)
    annotated_img = cv2.cvtColor(denoised, cv2.COLOR_GRAY2RGB)
    extracted_lines = []

    for (bbox, text, conf) in ocr_detections:
        extracted_lines.append(text)
        top_left = tuple(map(int, bbox[0]))
        bottom_right = tuple(map(int, bbox[2]))
        cv2.rectangle(annotated_img, top_left, bottom_right, (110, 142, 190), 2)

    # Structure extracted text into EHR JSON
    ehr_record = {
        "patient_info": {},
        "rom_measurements": {},
        "mmt_grades": {},
        "gait_assessment": {},
        "clinical_alerts": []
    }

    for line in extracted_lines:
        lower_line = line.lower()

        if "patient name" in lower_line:
            ehr_record["patient_info"]["name"] = line.split(":", 1)[-1].strip()
        elif "patient id" in lower_line:
            ehr_record["patient_info"]["id"] = line.split(":", 1)[-1].strip()
        elif "diagnosis" in lower_line:
            ehr_record["patient_info"]["diagnosis"] = line.split(":", 1)[-1].strip()

        rom_match = re.search(r'([a-zA-Z\s]+):\s*(\d+)\s*(?:deg|°|degrees)?', line, re.IGNORECASE)
        if rom_match and any(joint in lower_line for joint in NORMAL_ROM.keys()):
            joint_name = rom_match.group(1).strip().lower()
            measured_deg = int(rom_match.group(2))
            normal_deg = NORMAL_ROM.get(joint_name, 180)
            deficit = max(0, normal_deg - measured_deg)

            ehr_record["rom_measurements"][joint_name.title()] = {
                "measured_degrees": measured_deg,
                "normal_benchmark": normal_deg,
                "deficit_degrees": deficit
            }

            if deficit > (0.25 * normal_deg):
                ehr_record["clinical_alerts"].append(
                    f"Restricted {joint_name.title()}: {measured_deg}° (Deficit: {deficit}°)"
                )

        mmt_match = re.search(r'([a-zA-Z\s]+):\s*([0-5](?:\+|\-)?\s*/\s*5)', line)
        if mmt_match:
            muscle_group = mmt_match.group(1).strip()
            grade = mmt_match.group(2).replace(" ", "")
            ehr_record["mmt_grades"][muscle_group] = grade
            if grade.startswith(("0", "1", "2")):
                ehr_record["clinical_alerts"].append(
                    f"Weakness in {muscle_group} (MMT: {grade}) - Priority strengthening advised"
                )

        if "gait pattern" in lower_line:
            ehr_record["gait_assessment"]["pattern"] = line.split(":", 1)[-1].strip()
        elif "assistive device" in lower_line:
            ehr_record["gait_assessment"]["assistive_device"] = line.split(":", 1)[-1].strip()

    return annotated_img, ehr_record

# Build Aesthetic Pastel Theme UI
theme = gr.themes.Soft(
    primary_hue="teal",
    secondary_hue="slate",
    neutral_hue="stone",
    font=[gr.themes.GoogleFont("Plus Jakarta Sans"), "sans-serif"]
)

with gr.Blocks(theme=theme, title="Clinical Rehab & Gait/ROM OCR Digitizer") as demo:
    gr.Markdown(
        """
        # 🩺 Clinical Rehabilitation & Gait / ROM Sheet Digitizer
        **AI-Powered Optical Character Recognition (OCR) for Physical Therapy Evaluation Forms**  
        Upload a clinical Range of Motion (ROM), Manual Muscle Testing (MMT), and Gait assessment sheet—or click the sample clinical image below to extract structured Electronic Health Record (EHR) data automatically.
        """
    )

    with gr.Row():
        with gr.Column(scale=1):
            input_img = gr.Image(label="1. Upload Clinical Assessment Sheet", type="numpy")
            scan_btn = gr.Button("✨ Digitize Assessment Sheet", variant="primary")
            gr.Examples(
                examples=[[SAMPLE_PATH]],
                inputs=input_img,
                label="Sample Clinical Evaluation Sheet (Click to Load)"
            )

        with gr.Column(scale=1):
            output_img = gr.Image(label="2. OCR Text Detection Overlay (Preprocessed Scan)")
            output_json = gr.JSON(label="3. Structured EHR Output & Clinical Mobility Alerts")

    scan_btn.click(
        fn=digitize_rehab_sheet,
        inputs=input_img,
        outputs=[output_img, output_json]
    )

if __name__ == "__main__":
    demo.launch()