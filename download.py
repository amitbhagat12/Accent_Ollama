from faster_whisper import WhisperModel

model = WhisperModel(
    r"C:\Users\Amit.Bhagat\Downloads\Accent_Detection-main\faster-whisper",
    device="cpu",
    compute_type="int8"
)

print("Model loaded successfully")