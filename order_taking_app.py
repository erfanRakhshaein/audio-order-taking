RESTAURANT_CODE=2
RESTAURANT_NAME="کافی شاپ"
WAITER_CODE=70
WAITER_NAME="آقای سالاری"
bu = "http://172.16.151.87"
SOFTWARE='V3'

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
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
from requester import *
from utils import read_env_file
from enc import decode_array

ENV=read_env_file()

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024

model_path = ENV['VOSK_MODEL_PATH']
if not os.path.exists(model_path):
    print(f"Warning: Model not found at {model_path}")
    model = None
else:
    model = Model(model_path)
    print("Vosk model loaded successfully")

MENU = {
    "foods":[]
}


TABLES = [
        {"id": 1, "name": "میز ۱", "status": "available"},
        {"id": 2, "name": "میز ۲", "status": "available"},
        {"id": 3, "name": "میز ۳", "status": "occupied"},
        {"id": 4, "name": "میز ۴", "status": "available"},
        {"id": 5, "name": "میز ۵", "status": "reserved"},
        {"id": 6, "name": "میز ۶", "status": "available"},
        {"id": 7, "name": "میز ۷", "status": "available"},
        {"id": 8, "name": "میز ۸", "status": "occupied"},
    ]
# res = list_v1_restaurant_tables(bu,RESTAURANT_CODE)
# if res['success']:
#     TABLES=res["result"]

QUANTITY_KEYWORDS = {
    'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
    'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
    '1': 1, '2': 2, '3': 3, '4': 4, '5': 5,
    '6': 6, '7': 7, '8': 8, '9': 9, '10': 10,
    'a': 1, 'an': 1
}

def format_price(value):
    try:
        clean_value = str(value).replace(',', '').strip()
        return "{:,.0f}".format(float(clean_value))
    except (ValueError, TypeError):
        return value
app.jinja_env.filters['format_price'] = format_price

def convert_bonn_to_cart(bonn):
    foods = bonn['foods']
    cart=[]
    for food in foods:
        cart.append({
            'id': food['id'],
            'name': food['name'],
            'price': int(food['price']), 
            'quantity': food['count'],
            'from_bonn':True
        })
    return cart


def match_food_items(transcription):
    """
    Match transcribed text to menu items with proper disambiguation
    Returns: (matches, ambiguous, confidence)
    """
    start_time = time()
    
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
    scoring_start = time()
    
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
    
    scoring_time = time() - scoring_start
    print(f"⏱️ Scoring took: {scoring_time:.3f}s")
    
    # Sort by score descending
    scored_items.sort(key=lambda x: x[1], reverse=True)
    
    # Filter by threshold (70%)
    threshold = 85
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
            total_time = time() - start_time
            print(f"⏱️ Total matching time: {total_time:.3f}s")
            return [low_matches[0]], False, low_matches[0][1]
        print("  ❌ No matches found")
        total_time = time() - start_time
        print(f"⏱️ Total matching time: {total_time:.3f}s")
        return [], False, 0
    
    # Check for ambiguity
    if len(good_matches) > 1:
        top_score = good_matches[0][1]
        second_score = good_matches[1][1]
        
        # If top score is more than 20% better than second, it's clear
        if top_score - second_score > 20:
            print(f"  🎯 Clear winner: {good_matches[0][0]['name']} ({top_score:.1f}%)")
            print(f"     (Second best: {good_matches[1][0]['name']} ({second_score:.1f}%) - diff: {top_score - second_score:.1f}%)")
            total_time = time() - start_time
            print(f"⏱️ Total matching time: {total_time:.3f}s")
            return [good_matches[0]], False, top_score
        
        # Otherwise, it's ambiguous - return all matches
        print(f"  🤔 Ambiguous: {len(good_matches)} items with close scores")
        for item, score in good_matches:
            print(f"     {item['name']}: {score:.1f}%")
        total_time = time() - start_time
        print(f"⏱️ Total matching time: {total_time:.3f}s")
        return good_matches, True, top_score
    
    # Single match
    print(f"  🎯 Single match: {good_matches[0][0]['name']} ({good_matches[0][1]:.1f}%)")
    total_time = time() - start_time
    print(f"⏱️ Total matching time: {total_time:.3f}s")
    return good_matches, False, good_matches[0][1]

@app.route('/')
def index():
    ########################## #TOKEn

    if not 'token' in session:
        RAW_TOKEN = request.args.get('token')
        try:
            token = decode_array(RAW_TOKEN)
            session['token']=token
            session['raw_token']=RAW_TOKEN
        except:
            return jsonify({"success":False, "message":"token not set or is of invalid format"})
    else:
        try:
            token = session['token']
        except:
            return jsonify({"success":False, "message":"token not set or is of invalid format"})
        
    print(token)
    ########################## FILLOUT DATA
    global SOFTWARE,CLERK_ID,bu,RESTAURANT_CODE,WAITER_CODE,RESTAURANT_NAME,WAITER_NAME
    CLERK_ID=token['clerk']['id']
    RESTAURANT_CODE=token['restaurant']['id']
    RESTAURANT_NAME=token['restaurant']['name']
    WAITER_CODE=token['waiter']['id']
    WAITER_NAME=token['waiter']['name']
    bu=token['base_url']
    SOFTWARE=token['software']
    ############################################# UPDATE SESSION
    session['base_url']=token['base_url']
    session['software']=token['software']
    #############################################

    if SOFTWARE=='V3':
        res = list_restaurant_desks(bu,CLERK_ID)  
        if res:
            TABLES=res
            session['tables']=res
        else:
            return jsonify({"success":False, "message":"failed to read restaurant tables, might be an issue with the IP table"})
    elif SOFTWARE=='V1':
        res = list_v1_restaurant_tables(bu,RESTAURANT_CODE)
        if res:
            TABLES=res
            session['tables']=res
        else:
            return jsonify({"success":False, "message":"failed to read restaurant tables, might be an issue with the IP table"})
        
    if SOFTWARE=='V3':
        res_rsp = list_restaurant_foods(bu,1)
        if res_rsp:
            MENU['foods'] = res_rsp
        else:
            return jsonify({"success":False, "message":"failed to read foods, might be an issue with the IP table"})
    elif SOFTWARE=='V1':
        res_rsp = list_v1_restaurant_foods(bu,RESTAURANT_CODE)
        if res_rsp:
            MENU['foods'] = res_rsp
        else:
            return jsonify({"success":False, "message":"failed to read foods, might be an issue with the IP table"})

    
    ##############################################

    if 'cart' not in session:
        session['cart'] = []
    select_table=0
    if 'selected_table' in session:
        select_table=session['selected_table']
        print(f"there is a table, now passing to frontend id={select_table}")
    return render_template('index.html', menu=MENU['foods'], restaurant=RESTAURANT_NAME, waiter=WAITER_NAME, tables=TABLES, selected_table=select_table)

@app.route('/cart')
def cart_page():
    cart = session.get('cart', [])
    # Ensure all values are integers
    for item in cart:
        item['price'] = int(item['price']) if item['price'] else 0
        item['quantity'] = int(item['quantity']) if item['quantity'] else 0
    total = sum(int(item['price']) * int(item['quantity']) for item in cart)
    return render_template('cart.html', cart=cart, total=total)

@app.route('/upload_audio', methods=['POST'])
def upload_audio():
    try:
        total_start = time()
        
        # Step 1: Receive audio data
        receive_start = time()
        audio_data = request.json.get('audio_data')
        if not audio_data:
            return jsonify({'error': 'No audio data received'}), 400
        receive_time = time() - receive_start
        print(f"⏱️ Receive audio data: {receive_time:.3f}s")
        
        # Step 2: Decode audio
        decode_start = time()
        audio_bytes = base64.b64decode(audio_data.split(',')[1])
        decode_time = time() - decode_start
        print(f"⏱️ Decode audio: {decode_time:.3f}s")
        
        # Step 3: Transcribe
        transcribe_start = time()
        transcription = transcribe_audio_memory(audio_bytes)
        transcribe_time = time() - transcribe_start
        print(f"⏱️ Transcribe audio: {transcribe_time:.3f}s")
        print(f"📝 Transcription: '{transcription}'")
        
        trn_sep = transcription.split(' و ')
        if len(trn_sep)<=1:

            # Step 4: Match to menu
            match_start = time()
            matches, ambiguous, confidence = match_food_items(transcription)
            match_time = time() - match_start
            print(f"⏱️ Match to menu: {match_time:.3f}s")
            
            # Step 5: Extract quantity
            quantity_start = time()
            quantity = 1
            nums_in_ord = get_numbers(transcription)
            if nums_in_ord:
                quantity = int(nums_in_ord)
            quantity_time = time() - quantity_start
            print(f"⏱️ Extract quantity: {quantity_time:.3f}s")
            
            total_time = time() - total_start
            print(f"⏱️ TOTAL REQUEST TIME: {total_time:.3f}s")
            print("="*50)
            RET={
                'success': True,
                'transcription': transcription,
                'matches': [{'item': item, 'score': score} for item, score in matches],
                'ambiguous': ambiguous,
                'confidence': confidence,
                'quantity': quantity,
                'has_match': len(matches) > 0
            }

        else:
            send_mtch=[]
            for trn in trn_sep:
                matches, ambiguous, confidence = match_food_items(trn)
                if len(matches)==1:
                    quantity = 1
                    nums_in_ord = get_numbers(trn)
                    if nums_in_ord:
                        quantity = int(nums_in_ord)
                    cap = {
                        'item':matches[0][0],
                        'score':matches[0][1],
                        'qty':quantity
                    }
                    send_mtch.append(cap)
            RET={
                'success': True,
                'transcription': transcription,
                'matches': send_mtch,
                'ambiguous': False,
                'confidence': 100,
                'quantity': 1,
                'has_match': len(matches) > 0
            }

        return jsonify(RET)
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'error': str(e)}), 500

def transcribe_audio_memory(audio_bytes):
    if model is None:
        # return "Model not available"
        return input("type the input instead ")
        # return "قهوه فرانسه و آب پرتقال"
    
    try:
        # Step 1: Open WAV
        open_start = time()
        wav_io = io.BytesIO(audio_bytes)
        wf = wave.open(wav_io, 'rb')
        open_time = time() - open_start
        print(f"  ⏱️ Open WAV: {open_time:.3f}s")
        
        channels = wf.getnchannels()
        sample_width = wf.getsampwidth()
        framerate = wf.getframerate()
        
        if channels != 1 or sample_width != 2:
            wf.close()
            return "Audio format not supported"
        
        # Step 2: Initialize recognizer
        init_start = time()
        rec = KaldiRecognizer(model, framerate)
        init_time = time() - init_start
        print(f"  ⏱️ Initialize recognizer: {init_time:.3f}s")
        
        # Step 3: Process audio chunks
        process_start = time()
        transcription_parts = []
        chunk_size = 4000
        chunks_processed = 0
        
        while True:
            data = wf.readframes(chunk_size)
            if len(data) == 0:
                break
            chunks_processed += 1
            if rec.AcceptWaveform(data):
                result = json.loads(rec.Result())
                text = result.get('text', '').strip()
                if text:
                    transcription_parts.append(text)
        
        process_time = time() - process_start
        print(f"  ⏱️ Process {chunks_processed} chunks: {process_time:.3f}s")
        
        wf.close()
        
        # Step 4: Get final result
        final_start = time()
        final_result = json.loads(rec.FinalResult())
        final_text = final_result.get('text', '').strip()
        if final_text:
            transcription_parts.append(final_text)
        final_time = time() - final_start
        print(f"  ⏱️ Get final result: {final_time:.3f}s")
        
        result = " ".join(transcription_parts).strip() or "No speech detected"
        
        return result
        
    except Exception as e:
        print(f"Transcription error: {e}")
        return f"Transcription error: {str(e)}"

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    try:
        start_time = time()
        
        data = request.json
        item_id = data.get('item_id')
        quantity = int(data.get('quantity', 1))
        
        # Find the item in menu

        print(MENU)#LOG
        print(item_id)#LOG
        item = next((f for f in MENU['foods'] if int(f['id']) == item_id), None)
        if not item:
            return jsonify({'error': 'Item not found'}), 404
        
        if not item.get('available', True):
            return jsonify({'error': 'Item is not available'}), 400
        
        # Ensure cart exists
        if 'cart' not in session:
            session['cart'] = []
        
        # Check if item already in cart
        for cart_item in session['cart']:
            if cart_item['id'] == item_id:
                cart_item['quantity'] = int(cart_item.get('quantity', 0)) + quantity
                session.modified = True
                elapsed = time() - start_time
                print(f"⏱️ Add to cart (update): {elapsed:.3f}s")
                return jsonify({
                    'success': True, 
                    'message': f"Added {quantity} more {item['name']} to cart",
                    'cart': session['cart']
                })
        
        # Add new item
        session['cart'].append({
            'id': item['id'],
            'name': item['name'],
            'price': int(item['price']),  # Ensure integer
            'quantity': quantity,
            # 'unit': item['unit']
        })
        session.modified = True
        
        elapsed = time() - start_time
        print(f"⏱️ Add to cart (new): {elapsed:.3f}s")
        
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
        start_time = time()
        
        data = request.json
        item_id = data.get('item_id')
        
        if 'cart' in session:
            session['cart'] = [item for item in session['cart'] if item['id'] != item_id]
            session.modified = True
        
        elapsed = time() - start_time
        print(f"⏱️ Remove from cart: {elapsed:.3f}s")
        
        return jsonify({
            'success': True,
            'cart': session.get('cart', [])
        })
        
    except Exception as e:
        print(f"Error removing from cart: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/empty_cart',methods=['GET'])
def empty_cart():
    if 'cart' in session:
        session['cart']=[]
    
    return jsonify({"success":True, "message":"سبد خرید شما خالی شد"})

@app.route('/checkout', methods=['POST'])
def checkout():
    try:
        start_time = time()
        
        cart = session.get('cart', [])
        if not cart:
            return jsonify({'error': 'Cart is empty'}), 400
        
        # Ensure all values are integers for calculation
        total = sum(int(item.get('price', 0)) * int(item.get('quantity', 0)) for item in cart)
        table=session['selected_table']
        SOFTWARE=session['software']
        print(f"software is {SOFTWARE}")#LOG
        if SOFTWARE=='V1':                
            restaurantResponse = register_cart(cart,RESTAURANT_CODE,WAITER_CODE,table)
            if not restaurantResponse['success']:
                raise Exception(restaurantResponse['message'])
        elif  SOFTWARE=='V3':
            if 'active_bonn_id' in session:
                print(f"already has a bonn:  {session['active_bonn_id']} , editing")#LOG
                restaurantResponse = edit_v3_bonn(session['base_url'],
                                                  session['token']['clerk']['id'],
                                                  session['active_bonn_id'],
                                                  cart,
                                                  table)
                print(restaurantResponse)#LOG
            else:
                restaurantResponse = register_v3_cart(bu, 1, cart,RESTAURANT_CODE,WAITER_CODE,table)
            if not restaurantResponse['status']:
                raise Exception(restaurantResponse['message'])

        session['cart'] = []
        session.modified = True
        
        elapsed = time() - start_time
        print(f"⏱️ Checkout: {elapsed:.3f}s")
        
        #################### do a full reset upon checkout
        token=session['token']
        session.clear()
        session['token']=token
        session.modified=True
        ####################

        return jsonify({
            'success': True,
            'message': restaurantResponse['message'],
            'order': cart,
            'total': total
        })
        
    except Exception as e:
        print(f"Error during checkout: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/get_cart', methods=['GET'])
def get_cart():
    start_time = time()
    
    cart = session.get('cart', [])
    # Ensure all values are integers
    for item in cart:
        item['price'] = int(item.get('price', 0))
        item['quantity'] = int(item.get('quantity', 0))
    
    total = sum(int(item['price']) * int(item['quantity']) for item in cart)
    
    elapsed = time() - start_time
    print(f"⏱️ Get cart: {elapsed:.3f}s")
    
    return jsonify({
        'cart': cart,
        'total': total
    })

@app.route('/select_table', methods=['POST'])
def select_table():
    try:
        data = request.json
        table_id = data.get('table_id')
        
        if table_id :
            if 'selected_table' in session:
                if session['selected_table']==table_id:
                    return jsonify({'success': True, 'table_id': table_id, 'active_table_bonn':[]})

                
            print("table id was set")#LOG
            TABLES=session['tables']
            tbl = [t for t in TABLES if t['id']==table_id]
            if len(tbl)==1:
                print("table id was valid")#LOG
                tbl=tbl[0]
                print(tbl)#LOG
                bu="http://10.1.3.35:8882"
                active_table_bonn=view_v3_bonn(bu,1,tbl['RestaurantBonnID'])
                print(active_table_bonn)#LOG
                if active_table_bonn and active_table_bonn['status']:
                    active_table_bonn=active_table_bonn['data']['bonn']
                    session['active_bonn_id']=active_table_bonn['id']
                else:
                    active_table_bonn=None
                print(active_table_bonn)

                if active_table_bonn:
                    cart = convert_bonn_to_cart(active_table_bonn)
                    if 'cart' not in session:
                        session['cart']=[]
                        session['cart']=cart
                    else:
                        session['cart']=session['cart']+cart
                else:
                    session['cart']=[]


                session['selected_table'] = table_id
                session.modified = True
                return jsonify({'success': True, 'table_id': table_id, 'active_table_bonn':active_table_bonn})
        
        return jsonify({'error': 'No table ID provided'}), 400
        
    except Exception as e:
        print(f"Error selecting table: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=ENV['PORT'] )

    # ,ssl_context=('./172.16.151.87.pem', './172.16.151.87-key.pem')
