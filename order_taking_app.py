from flask import Flask, render_template, request, jsonify, session
import os
import base64
import json
from vosk import Model, KaldiRecognizer
import io
import wave
from thefuzz import fuzz, process
from datetime import datetime
from w2n import get_numbers
app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Required for session
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max

# Initialize Vosk model
model_path = "/home/eniac/RES/vosk-model-fa-0.5"
if not os.path.exists(model_path):
    print(f"Warning: Model not found at {model_path}")
    model = None
else:
    model = Model(model_path)
    print("Vosk model loaded successfully")

# Menu data
MENU = {
    "foods": [
        {
            "id": 24,
            "price": 1000,
            "name": "ماست خیار",
            "unit": "Plate",
            "available": True
        },
        {
            "id": 25,
            "price": 1500,
            "name": "ماست موسیر",
            "unit": "Plate",
            "available": True
        },
        {
            "id": 26,
            "price": 2000,
            "name": "ماست بادمجان",
            "unit": "Plate",
            "available": False
        },
        {
            "id": 27,
            "price": 1500,
            "name": "سالاد شیرازی",
            "unit": "Plate",
            "available": True
        },
        {
            "id": 28,
            "price": 9000,
            "name": "سالاد سزار با جوجه",
            "unit": "Plate",
            "available": True
        },
        {
            "id": 29,
            "price": 240000,
            "name": "قورمه سبزی",
            "unit": "Plate",
            "available": True
        },
        {
            "id": 30,
            "price": 300000,
            "name": "کباب کوبیده",
            "unit": "Plate",
            "available": True
        },
    ]
}

# Extract food names for matching
FOOD_NAMES = [item['name'].lower() for item in MENU['foods']]
FOOD_DICT = {item['name'].lower(): item for item in MENU['foods']}

# Keywords for quantity and action detection
QUANTITY_KEYWORDS = {
    'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
    'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
    '1': 1, '2': 2, '3': 3, '4': 4, '5': 5,
    '6': 6, '7': 7, '8': 8, '9': 9, '10': 10,
    'a': 1, 'an': 1
}

ACTION_KEYWORDS = ['add', 'order', 'get', 'i want', 'i would like', 'please', 'can i have']

def match_food_item(transcription):
    """
    Match transcribed text to menu items using fuzzy logic
    Returns: (matched_item, confidence_score, quantity)
    """
    if not transcription:
        return None, 0, 1
    
    text = transcription.lower().strip()
    
    # Extract quantity if mentioned
    quantity = 1
    numbers_in_ord = get_numbers(text)
    if numbers_in_ord:
        quantity=numbers_in_ord
    # words = text.split()
    # for i, word in enumerate(words):
    #     if word in QUANTITY_KEYWORDS:
    #         quantity = QUANTITY_KEYWORDS[word]
    #         # Remove quantity word from text for better matching
    #         words.pop(i)
    #         text = ' '.join(words)
    #         break
    
    # Remove action keywords
    for keyword in ACTION_KEYWORDS:
        text = text.replace(keyword, '').strip()
    
    # Find the best match using fuzzy matching
    best_match = None
    best_score = 0
    
    for food_name in FOOD_NAMES:
        # Calculate similarity
        score = fuzz.ratio(text, food_name)
        # Also check partial match
        partial_score = fuzz.partial_ratio(text, food_name)
        # Use the higher of the two scores
        final_score = max(score, partial_score)
        
        if final_score > best_score:
            best_score = final_score
            best_match = food_name
    
    # Only accept matches with confidence > 60%
    if best_score < 60:
        return None, best_score, quantity
    
    # Check if item is available
    item = FOOD_DICT.get(best_match)
    if item and not item.get('available', True):
        return item, best_score, quantity
    
    return item, best_score, quantity

@app.route('/')
def index():
    # Initialize cart in session
    if 'cart' not in session:
        session['cart'] = []
    return render_template('index.html', menu=MENU['foods'])

@app.route('/upload_audio', methods=['POST'])
def upload_audio():
    try:
        # Get the audio data from the request
        audio_data = request.json.get('audio_data')
        if not audio_data:
            return jsonify({'error': 'No audio data received'}), 400
        
        # Decode base64 audio data
        audio_bytes = base64.b64decode(audio_data.split(',')[1])
        
        # Transcribe from in-memory WAV
        transcription = transcribe_audio_memory(audio_bytes)
        
        # Match to menu item
        matched_item, confidence, quantity = match_food_item(transcription)
        
        return jsonify({
            'success': True,
            'transcription': transcription,
            'matched_item': matched_item,
            'confidence': confidence,
            'quantity': quantity,
            'has_match': matched_item is not None
        })
        
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'error': str(e)}), 500

def transcribe_audio_memory(audio_bytes):
    """
    Transcribe audio from in-memory bytes (WAV format)
    """
    if model is None:
        return "Model not available"
    
    try:
        wav_io = io.BytesIO(audio_bytes)
        wf = wave.open(wav_io, 'rb')
        
        channels = wf.getnchannels()
        sample_width = wf.getsampwidth()
        framerate = wf.getframerate()
        
        if channels != 1 or sample_width != 2:
            wf.close()
            return "Audio format not supported"
        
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
        
        final_result = json.loads(rec.FinalResult())
        final_text = final_result.get('text', '').strip()
        if final_text:
            transcription_parts.append(final_text)
        
        return " ".join(transcription_parts).strip() or "No speech detected"
        
    except Exception as e:
        print(f"Transcription error: {e}")
        return f"Transcription error: {str(e)}"

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    try:
        data = request.json
        item_id = data.get('item_id')
        quantity = data.get('quantity', 1)
        
        # Find the item in menu
        item = next((f for f in MENU['foods'] if f['id'] == item_id), None)
        if not item:
            return jsonify({'error': 'Item not found'}), 404
        
        # Check availability
        if not item.get('available', True):
            return jsonify({'error': 'Item is not available'}), 400
        
        # Add to cart (session)
        if 'cart' not in session:
            session['cart'] = []
        
        # Check if item already in cart
        for cart_item in session['cart']:
            if cart_item['id'] == item_id:
                cart_item['quantity'] += quantity
                session.modified = True
                return jsonify({
                    'success': True, 
                    'message': f"Added {quantity} more {item['name']} to cart",
                    'cart': session['cart']
                })
        
        # Add new item
        session['cart'].append({
            'id': item['id'],
            'name': item['name'],
            'price': item['price'],
            'quantity': quantity,
            'unit': item['unit']
        })
        session.modified = True
        
        return jsonify({
            'success': True,
            'message': f"Added {quantity} {item['name']} to cart",
            'cart': session['cart']
        })
        
    except Exception as e:
        print(f"Error adding to cart: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/remove_from_cart', methods=['POST'])
def remove_from_cart():
    try:
        data = request.json
        item_id = data.get('item_id')
        
        if 'cart' in session:
            session['cart'] = [item for item in session['cart'] if item['id'] != item_id]
            session.modified = True
        
        return jsonify({
            'success': True,
            'cart': session.get('cart', [])
        })
        
    except Exception as e:
        print(f"Error removing from cart: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/checkout', methods=['POST'])
def checkout():
    try:
        cart = session.get('cart', [])
        if not cart:
            return jsonify({'error': 'Cart is empty'}), 400
        
        # Calculate total
        total = sum(item['price'] * item['quantity'] for item in cart)
        
        # Clear cart
        session['cart'] = []
        session.modified = True
        
        return jsonify({
            'success': True,
            'message': 'Order placed successfully!',
            'order': cart,
            'total': total
        })
        
    except Exception as e:
        print(f"Error during checkout: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/get_cart', methods=['GET'])
def get_cart():
    return jsonify({
        'cart': session.get('cart', []),
        'total': sum(item['price'] * item['quantity'] for item in session.get('cart', []))
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)