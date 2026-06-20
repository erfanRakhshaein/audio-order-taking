from flask import Flask, render_template, request, jsonify, session
import os
import base64
import json
from vosk import Model, KaldiRecognizer
import io
import wave
from thefuzz import fuzz, process
from collections import defaultdict
from w2n import get_numbers
from time import time

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024

# Initialize Vosk model
model_path = "/home/eniac/RES/vosk-model-fa-0.5"
if not os.path.exists(model_path):
    print(f"Warning: Model not found at {model_path}")
    model = None
else:
    model = Model(model_path)
    print("Vosk model loaded successfully")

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

QUANTITY_KEYWORDS = {
    'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
    'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
    '1': 1, '2': 2, '3': 3, '4': 4, '5': 5,
    '6': 6, '7': 7, '8': 8, '9': 9, '10': 10,
    'a': 1, 'an': 1
}

def match_food_items(transcription):
    """
    Match transcribed text to menu items with proper disambiguation
    Returns: (matches, ambiguous, confidence)
    """
    if not transcription:
        return [], False, 0
    
    text = transcription.lower().strip()
    
    # Extract quantity
    quantity = 1
    words = text.split()
    for i, word in enumerate(words):
        if word in QUANTITY_KEYWORDS:
            quantity = QUANTITY_KEYWORDS[word]
            words.pop(i)
            text = ' '.join(words)
            break
    
    # Remove common filler words
    filler_words = ['i', 'want', 'would', 'like', 'please', 'can', 'have', 
                   'get', 'order', 'me', 'a', 'an', 'the', 'some', 'for']
    cleaned_words = [w for w in text.split() if w not in filler_words]
    cleaned_text = ' '.join(cleaned_words)
    
    print(f"\n🔍 Matching: '{cleaned_text}'")
    
    # Score all items
    scored_items = []
    
    for item in MENU['foods']:
        # Skip unavailable items
        if not item.get('available', True):
            print(f"  ⚠️ {item['name']}: Unavailable - skipped")
            continue
            
        # Calculate multiple scores
        name_score = fuzz.ratio(cleaned_text, item['name'].lower())
        name_partial = fuzz.partial_ratio(cleaned_text, item['name'].lower())
        
        # Check keyword matches
        keyword_scores = []
        for keyword in item.get('keywords', []):
            keyword_scores.append(fuzz.ratio(cleaned_text, keyword.lower()))
            keyword_scores.append(fuzz.partial_ratio(cleaned_text, keyword.lower()))
        
        # If we have keywords, use the best keyword score
        keyword_best = max(keyword_scores) if keyword_scores else 0
        
        # Also check individual word matches
        word_scores = []
        for word in cleaned_text.split():
            if len(word) > 2:  # Only meaningful words
                word_scores.append(fuzz.ratio(word, item['name'].lower()))
                for keyword in item.get('keywords', []):
                    word_scores.append(fuzz.ratio(word, keyword.lower()))
        
        word_best = max(word_scores) if word_scores else 0
        
        # Combine scores with weights
        final_score = max(
            name_score * 1.0,
            name_partial * 0.9,
            keyword_best * 0.8,
            word_best * 0.6
        )
        
        # Boost score if the item name appears as a substring
        if item['name'].lower() in cleaned_text:
            final_score = max(final_score, 95)
        
        # Boost score if keywords appear
        for keyword in item.get('keywords', []):
            if keyword.lower() in cleaned_text:
                final_score = max(final_score, 90)
        
        scored_items.append((item, final_score))
        
        print(f"  {item['name']}: {final_score:.1f}%")
    
    # Sort by score descending
    scored_items.sort(key=lambda x: x[1], reverse=True)
    
    # Filter by threshold (70%)
    threshold = 70
    good_matches = [(item, score) for item, score in scored_items if score >= threshold]
    
    print(f"\n📊 Good matches (>= {threshold}%): {len(good_matches)}")
    for item, score in good_matches:
        print(f"  ✅ {item['name']}: {score:.1f}%")
    
    if not good_matches:
        # If no matches above threshold, try lower threshold but mark as low confidence
        threshold_low = 50
        low_matches = [(item, score) for item, score in scored_items if score >= threshold_low]
        if low_matches:
            print(f"  ⚠️ Low confidence match: {low_matches[0][0]['name']} ({low_matches[0][1]:.1f}%)")
            return [low_matches[0]], False, low_matches[0][1]
        print("  ❌ No matches found")
        return [], False, 0
    
    # Check for ambiguity
    if len(good_matches) > 1:
        top_score = good_matches[0][1]
        second_score = good_matches[1][1]
        
        # If top score is more than 20% better than second, it's clear
        if top_score - second_score > 20:
            print(f"  🎯 Clear winner: {good_matches[0][0]['name']} ({top_score:.1f}%)")
            print(f"     (Second best: {good_matches[1][0]['name']} ({second_score:.1f}%) - diff: {top_score - second_score:.1f}%)")
            return [good_matches[0]], False, top_score
        
        # Otherwise, it's ambiguous - return all matches
        print(f"  🤔 Ambiguous: {len(good_matches)} items with close scores")
        for item, score in good_matches:
            print(f"     {item['name']}: {score:.1f}%")
        return good_matches, True, top_score
    
    # Single match
    print(f"  🎯 Single match: {good_matches[0][0]['name']} ({good_matches[0][1]:.1f}%)")#LOG
    return good_matches, False, good_matches[0][1]

@app.route('/')
def index():
    if 'cart' not in session:
        session['cart'] = []
    return render_template('index.html', menu=MENU['foods'])

@app.route('/upload_audio', methods=['POST'])
def upload_audio():
    try:
        audio_data = request.json.get('audio_data')
        if not audio_data:
            return jsonify({'error': 'No audio data received'}), 400
        
        audio_bytes = base64.b64decode(audio_data.split(',')[1])
        transcription = transcribe_audio_memory(audio_bytes)
        
        print(f"\n📝 Transcription: '{transcription}'")#LOG
        
        # Match to menu items with disambiguation
        matches, ambiguous, confidence = match_food_items(transcription)
        
        # Extract quantity from transcription
        quantity = 1
        nums_in_ord = get_numbers(transcription)
        if nums_in_ord:
            quantity=nums_in_ord
        # for word in transcription.lower().split():
        #     if word in QUANTITY_KEYWORDS:
        #         quantity = QUANTITY_KEYWORDS[word]
        #         break
        
        return jsonify({
            'success': True,
            'transcription': transcription,
            'matches': [{'item': item, 'score': score} for item, score in matches],
            'ambiguous': ambiguous,
            'confidence': confidence,
            'quantity': quantity,
            'has_match': len(matches) > 0
        })
        
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'error': str(e)}), 500

def transcribe_audio_memory(audio_bytes):
    if model is None:
        return "Model not available"
    
    try:
        bt=time()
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
        print(f"trn took {time()-bt}")#LOG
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
        
        item = next((f for f in MENU['foods'] if f['id'] == item_id), None)
        if not item:
            return jsonify({'error': 'Item not found'}), 404
        
        if not item.get('available', True):
            return jsonify({'error': 'Item is not available'}), 400
        
        if 'cart' not in session:
            session['cart'] = []
        
        for cart_item in session['cart']:
            if cart_item['id'] == item_id:
                cart_item['quantity'] += quantity
                session.modified = True
                return jsonify({
                    'success': True, 
                    'message': f"Added {quantity} more {item['name']} to cart",
                    'cart': session['cart']
                })
        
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
        
        total = sum(item['price'] * item['quantity'] for item in cart)
        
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