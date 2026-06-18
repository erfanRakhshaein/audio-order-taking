from flask import Flask, render_template, request, jsonify
import os
import base64
import json
from vosk import Model, KaldiRecognizer
import io
import wave

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024

# Initialize Vosk model
model_path = "/home/eniac/RES/vosk-model-fa-0.5"
if not os.path.exists(model_path):
    print(f"Warning: Model not found at {model_path}")
    model = None
else:
    model = Model(model_path)
    print("Vosk model loaded successfully")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload_audio', methods=['POST'])
def upload_audio():
    try:
        # Get the audio data from the request
        audio_data = request.json.get('audio_data')
        if not audio_data:
            return jsonify({'error': 'No audio data received'}), 400
        
        # Decode base64 audio data
        audio_bytes = base64.b64decode(audio_data.split(',')[1])
        
        # Transcribe directly from in-memory WAV
        transcription = transcribe_audio_memory(audio_bytes)
        
        return jsonify({
            'success': True,
            'transcription': transcription
        })
        
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'error': str(e)}), 500

def transcribe_audio_memory(audio_bytes):
    """
    Transcribe audio from in-memory bytes (WAV format)
    """
    if model is None:
        return "Model not available. Please check the model path."
    
    try:
        # Create a file-like object from bytes
        wav_io = io.BytesIO(audio_bytes)
        
        # Open the WAV from the BytesIO object
        wf = wave.open(wav_io, 'rb')
        
        channels = wf.getnchannels()
        sample_width = wf.getsampwidth()
        framerate = wf.getframerate()
        
        print(f"WAV params: channels={channels}, sample_width={sample_width}, framerate={framerate}")
        
        # Check if audio is in correct format for Vosk
        if channels != 1:
            return "Audio must be mono"
        if sample_width != 2:
            return "Audio must be 16-bit"
        
        rec = KaldiRecognizer(model, framerate)
        
        transcription_parts = []
        chunk_size = 4000
        
        while True:
            data = wf.readframes(chunk_size)
            if len(data) == 0:
                break
            if rec.AcceptWaveform(data):
                result = json.loads(rec.Result())
                text = result.get('text', '').strip()
                if text:
                    transcription_parts.append(text)
        
        wf.close()
        
        # Get final result
        final_result = json.loads(rec.FinalResult())
        final_text = final_result.get('text', '').strip()
        if final_text:
            transcription_parts.append(final_text)
        
        result_text = " ".join(transcription_parts).strip()
        return result_text if result_text else "No speech detected"
        
    except Exception as e:
        print(f"Transcription error: {e}")
        return f"Transcription error: {str(e)}"

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)