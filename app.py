from flask import Flask, render_template, request, jsonify
import os
import base64
from datetime import datetime
import wave
import io
from utils import send_on_pipe, receive_on_pipe
from trn import tanscribe

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max

WORKING_DIR="/home/eniac/LAB/stt_order_taking"
# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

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
        
        # Save as WAV file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'audio_{timestamp}.wav'
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        # Since we're receiving raw audio data, we need to create a WAV file
        # The audio is coming from the browser as raw PCM data
        with open(filepath, 'wb') as f:
            f.write(audio_bytes)
        
        # If the audio is in WAV format from the browser, we can use it directly
        # Otherwise, we need to convert it to proper WAV format
        
        # For now, let's assume we receive raw PCM data and wrap it in WAV
        # Convert to proper WAV format if needed
        try:
            # Try to open as WAV to validate
            with wave.open(filepath, 'rb') as wav:
                params = wav.getparams()
                print(f"WAV params: {params}")
        except:
            # If not valid WAV, we need to convert raw PCM to WAV
            # For simplicity, we'll re-save with proper WAV header
            # This is a basic implementation - you may need to adjust sample rate etc.
            with wave.open(filepath, 'wb') as wav:
                wav.setnchannels(1)  # mono
                wav.setsampwidth(2)  # 16-bit
                wav.setframerate(44100)  # 44.1kHz
                wav.writeframes(audio_bytes)
        
        transcription = transcribe_audio(filepath)
        
        return jsonify({
            'success': True,
            'filename': filename,
            'transcription': transcription
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def transcribe_audio(filepath):
    full_path=f"{WORKING_DIR}/{filepath}"
    print(f"the full path is {full_path}")
    trn = tanscribe(full_path)
    print(f"trn = {trn}")
    return trn

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)