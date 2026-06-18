import os
import json
import subprocess
from vosk import Model, KaldiRecognizer
import wave


model_path = "/home/eniac/RES/vosk-model-fa-0.5"


if not os.path.exists(model_path):
    print(f"Model not found at {model_path}")
    exit(1)

model = Model(model_path)

def tanscribe(filePath):
    mp3_file_path = filePath
    process = subprocess.Popen(
        ['ffmpeg', '-loglevel', 'quiet', '-i', mp3_file_path,
        '-ar', '16000', '-ac', '1', '-f', 's16le', '-'],
        stdout=subprocess.PIPE
    )

    rec = KaldiRecognizer(model, 16000)

    transcription = []
    while True:
        data = process.stdout.read(4000)
        if len(data) == 0:
            break
        if rec.AcceptWaveform(data):
            result = json.loads(rec.Result())
            transcription.append(result.get('text', ''))

    final_result = json.loads(rec.FinalResult())
    transcription.append(final_result.get('text', ''))

    return(" ".join(transcription))

######################################################## #MAIN ########################################
