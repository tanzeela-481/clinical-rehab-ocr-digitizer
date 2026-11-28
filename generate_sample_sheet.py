from PIL import Image, ImageDraw, ImageFont

def create_rehab_form(filename="sample_rehab_sheet.png"):
    # Create a white A4-proportion canvas
    width, height = 850, 1100
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)

    # Load default font
    font = ImageFont.load_default()

    # Draw outer border and header
    draw.rectangle([30, 30, width - 30, height - 30], outline="black", width=3)
    draw.text((50, 50), "CLINICAL REHABILITATION & GAIT / ROM ASSESSMENT SHEET", fill="black", font=font)
    draw.line([30, 80, width - 30, 80], fill="black", width=2)

    # Patient Metadata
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

    y_position = 110
    for line in lines:
        draw.text((50, y_position), line, fill="black", font=font)
        y_position += 42

    img.save(filename)
    print(f"Sample clinical assessment sheet saved as {filename}")

if __name__ == "__main__":
    create_rehab_form()