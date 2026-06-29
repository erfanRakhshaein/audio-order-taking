import  requests
from enc import encode_array, decode_array
from datetime import datetime, timezone
import hashlib
import base64
import phpserialize


def convert_cart_bonnFoods(cart):
    foods=[]
    for fd in cart:
        food={
            "id":fd['id'],
            "food_id":fd['id'],
            "count":fd['quantity'],
            "price_with_discount":fd['price'],
            "price":fd['price'],
            "sum_price":fd['price'],
            "service":0,
            "discount_club":0,
            "discount_manager":0,
            "tax":0,

        }
        foods.append(food)
    return foods


def generate_password(raw_string):
    """
    Generate password following the chain:
    rawString -> MD5 -> SHA256 -> Base64
    """
    # Step 1: MD5 hash of raw string
    md5_hash = hashlib.md5(raw_string.encode('utf-8')).hexdigest()
    
    # Step 2: SHA256 of the MD5 hash
    sha256_hash = hashlib.sha256(md5_hash.encode('utf-8')).hexdigest()
    
    # Step 3: Base64 encode the SHA256 hash
    base64_encoded = base64.b64encode(sha256_hash.encode('utf-8')).decode('utf-8')
    
    return base64_encoded


def curr_time_formatted():
    now_utc = datetime.now(timezone.utc)
    formatted_time = now_utc.strftime('%Y-%m-%dT%H:%M:%SZ')
    return formatted_time

        
        # HXP6kx22QDNNg7qTZ8VC1za4dgrF4qvs
def make_token(clerk_id):
    token_array={
        # "username":"bak",
        # "password":"mahiat",
        "username":"helper_ai",
        "password":"helper_ai%(!1111ST@H*",
        # "username":"voice_ordering",
        # "password":"vo123456",

        "ClerkID":int(clerk_id),
        "timestamp":curr_time_formatted()
    }
    token = encode_array(token_array,'HXP6kx22QDNNg7qTZ8VC1za4dgrF4qvs')
    return token

def make_v1_token(dct):
    serial_bytes = phpserialize.dumps(dct)
    first_md5 = hashlib.md5(serial_bytes).hexdigest()
    final_md5 = hashlib.md5(first_md5.encode('utf-8')).hexdigest()
    return final_md5
#____________________________________________________________________READ FUNDAMENTAL INFO (CODDING)
def get_configs(base_url, clerk_id, config_names):
    url = f"{base_url}/api/config/get-config"
    body = {
    "config_names": config_names
    }
    headers={
        'accept': 'application/json',
        'X-IP-Table-Authorization':make_token(clerk_id)
    }

    rsp = requests.post(url,headers=headers, json=body)
    return rsp.text

def list_roomkinds(base_url, clerk_id):
    url  = f"{base_url}/api/reception/room-kinds/list?per_page=100&page=1"
    headers={
        'accept': 'application/json',
        'X-IP-Table-Authorization':make_token(clerk_id)
    }
    rsp = requests.get(url, headers=headers)
    return rsp.json()

def list_hotel_rooms(base_url, clerk_id, inactive=0, record_per_page=100, page=1):
    url = f"{base_url}/api/reception/rooms?RoomDisActivity={inactive}&per_page={record_per_page}&page={page}&with[]=roomKind&with[]=roomStatus"
    headers={
        'accept': 'application/json',
        'X-IP-Table-Authorization':make_token(clerk_id)
    }
    rsp = requests.get(url, headers=headers)
    return rsp.json()

def list_engineering_units(base_url, clerk_id, record_per_page=100, page=1):
    url = f"{base_url}/api/engineering/unit/index?per_page={record_per_page}&page={page}"
    headers={
        'accept': 'application/json',
        'X-IP-Table-Authorization':make_token(clerk_id)
    }
    rsp = requests.get(url, headers=headers)
    return rsp.json()

def get_all_pda(base_url, clerk_id):
    url = f"{base_url}/api/restaurant/rack/get-all-pda"
    headers={
        'accept': 'application/json',
        'X-IP-Table-Authorization':make_token(clerk_id)
    }
    rsp = requests.get(url, headers=headers)
    return rsp.json()
#____________________________________________________________________READ DATA (DATA)
def read_register_list(base_url, clerk_id, today_checkout):
    url = f"{base_url}/api/reception/registers?search=&CheckoutStatus=0&today_checkout={today_checkout}&page=0"
    print(f"attempting url {url}, clerk = {clerk_id} and today checkout = {today_checkout}")#LOG
    headers={
        'accept': 'application/json',
        'X-IP-Table-Authorization':make_token(clerk_id)
    }
    rsp = requests.get(url, headers=headers)
    return rsp.json()

ROOMS_DEFAULT=[{"room_kind_id":5,"adult_count":0,"room_kind_bed":2,"room_kind_bed_extra":0,"id":"a0.00159277384782186b","child_count":0,"from_date":"2025-10-18","to_date":"2025-10-19","nights":1,"rate":0,"amount":0,"short_name_room_kind":"J-Twin","count":0},{"room_kind_id":4,"adult_count":0,"room_kind_bed":4,"room_kind_bed_extra":2,"id":"a0.12321588937961936b","child_count":0,"from_date":"2025-10-18","to_date":"2025-10-19","nights":1,"rate":0,"amount":0,"short_name_room_kind":"ex+","count":0},{"room_kind_id":3,"adult_count":0,"room_kind_bed":4,"room_kind_bed_extra":2,"id":"a0.4023633566143221b","child_count":0,"from_date":"2025-10-18","to_date":"2025-10-19","nights":1,"rate":0,"amount":0,"short_name_room_kind":"EXECUTIVE","count":0},{"room_kind_id":2,"adult_count":0,"room_kind_bed":4,"room_kind_bed_extra":1,"id":"a0.5507034009506442b","child_count":0,"from_date":"2025-10-18","to_date":"2025-10-19","nights":1,"rate":0,"amount":0,"short_name_room_kind":"SENIOR","count":0},{"room_kind_id":1,"adult_count":0,"room_kind_bed":2,"room_kind_bed_extra":0,"id":"a0.18195733681040793b","child_count":0,"from_date":"2025-10-18","to_date":"2025-10-19","nights":1,"rate":0,"amount":0,"short_name_room_kind":"JUNIOR","count":0}]
def get_reserve_availability_on_date(base_url, clerk_id, room_items=ROOMS_DEFAULT):
    url = f"{base_url}/api/reservation/reservation/get-reserve-ability-on-date"
    body = {
      "reservation_kind_id": 1,
      "reservation_method_id": 1,
      "check_in_travel_with_id": 0,
      "check_out_travel_with_id": 0,
      "Lunch_FullBoard": 0,
      "person_night_rate": None,
      "person_night_rate_status": 0,
      "guest_type_id": 0,
      "breakfast": 1,
      "lunch": 0,
      "dinner": 0,
      "input_view_kind": 1,
      "CurrencyID": 0,
      "room_items": room_items,
      "nationality_id": 67,
      "is_company_changed": False,
      "is_currency_changed": False
    }
    headers={
        'accept': 'application/json',
        'X-IP-Table-Authorization':make_token(clerk_id)
    }

    rsp = requests.post(url,headers=headers, json=body)
    return rsp.json()

def list_engineering_tasks(base_url, clerk_id, status=0, records_per_page=100, page=1):
    url = f"{base_url}/api/engineering/failure-item/index?per_page=100&page=1&status=0"
    headers = {
        "accept": "application/json",
        "X-IP-Table-Authorization": make_token(clerk_id),
    }
    rsp = requests.get(url, headers=headers)
    return rsp.json()

def list_restaurant_foods(base_url, clerk_id):
    try:
        url = f"{base_url}/api/restaurant/rack/get-foods"
        headers = {
            "accept": "application/json",
            "X-IP-Table-Authorization": make_token(clerk_id),
        }
        rsp = requests.get(url, headers=headers)
        rsp = rsp.json()
        foods=[]
        for fd in rsp['data']['foods']:
            food={
                'id':fd['id'],
                'available':fd['qty'],
                'name':fd['food_name'],
                'price':fd['price'],
                'from_bonn':False
            }
            foods.append(food)

        return foods

    except:
        return False

def list_restaurant_desks(base_url, clerk_id):
    url = f"{base_url}/api/restaurant/rack/get-desks"
    headers = {
        "accept": "application/json",
        "X-IP-Table-Authorization": make_token(clerk_id),
    }
    rsp = requests.get(url, headers=headers)
    response=rsp.json()
    if response['status']:
        tables=[]
        for tbl in response['data']['records']:
            table={
                "id":tbl['desk_number'],
                "name":f"میز شماره {tbl['desk_number']}",
                "status":'available' if tbl['occupy_status']==0 else 'occupied',
                "RestaurantBonnID":tbl['RestaurantBonnID']
                }
            tables.append(table)
        
        return tables

    return {'success':False}
#____________________________________________________________________READ REPORTS (META DATA)
def read_occupancy_percentage(base_url,clerk_id,from_date, to_date):
    url = f"{base_url}/api/reservation/reports/occupancy?from_date={from_date}&to_date={to_date}&page=1"
    headers={
        'accept': 'application/json',
        'X-IP-Table-Authorization':make_token(clerk_id)
    }
    rsp = requests.get(url, headers=headers)
    return rsp.json()

def read_past15days_roomkind_sales(base_url, clerk_id):
    url  = f"{base_url}/api/widgets/room-kinds-sale-report"
    headers={
        'accept': 'application/json',
        'X-IP-Table-Authorization':make_token(clerk_id)
    }
    rsp = requests.get(url, headers=headers)
    return rsp.json()

#____________________________________________________________________ACTIONS (WRITE DATA)
def create_engineering_task(base_url, clerk_id, room_id, description, facilities, place_id=None):
    url = f"{base_url}/api/engineering/failure-item/store"
    headers={
        'accept': 'application/json',
        'X-IP-Table-Authorization':make_token(clerk_id)
    }
    body={
        "desc":description,
        "room_id":room_id,
        "place_id":place_id,
        "unit_facilities_ids":facilities
        }
    rsp = requests.post(url,headers=headers, json=body)
    return rsp.json()

def make_room_dirty(base_url, clerk_id, room_id):
    url = f"{base_url}/api/housekeeping/rooms/dirty/{str(room_id)}"
    headers={
        'accept': 'application/json',
        'X-IP-Table-Authorization':make_token(clerk_id)
    }
    body={
        "priority":0
        }
    rsp = requests.put(url,headers=headers, json=body)
    return rsp.text

def report_error(base_url, clerk_id, 
                 message="something went wrong",
                 stack_trace="none",
                 exception="unknown error",
                 status_code=500,
                 err_bearing_url="none",
                 extra_data="none"       
                 ):
    url = f"{base_url}/api/system/error-logs/helper-ai"
    headers={
        'accept': 'application/json',
        'X-IP-Table-Authorization':make_token(clerk_id)
    }
    body={
        "message": message,
        "stack_trace": stack_trace,
        "exception": exception,
        "status_code": status_code,
        "url": err_bearing_url,
        "extra_data": extra_data
        }
    rsp = requests.post(url,headers=headers, json=body)
    return rsp.json()


def list_v1_restaurant_foods(base_url, restaurant_id):
    raw_string = "miriumertu"
    url = f"{base_url}/hotel/agency/api/restaurant/app.php"
    password = generate_password(raw_string)
    body = {"user": "bakold", 
        "pass": password,
        "action":"food_list",
        "restaurant_id":restaurant_id
        }
    response = requests.post(url, data=body)
    response = response.json()
    if response["success"]:
        for pos, row in enumerate(response["result"]):
            response["result"][pos]["id"] = int(row['id'])

    return response

def list_v1_restaurant_tables(base_url,restaurant_id):
    try:
        url = f"{base_url}/hotel/agency/api/restaurant/app.php"
        raw_string = "miriumertu"
        password = generate_password(raw_string)
        body = {"user": "bakold", 
            "pass": password,
            "action":"desk_list",
            "restaurant_id":restaurant_id
            }
        response = requests.post(url, data=body)
        response = response.json()
        if response["success"]:
            for pos, row in enumerate(response["result"]):
                response["result"][pos]["id"] = int(row['id'])
                response["result"][pos]["name"] = f"میز شماره {row['id']}"
                response["result"][pos]["status"] = 'occupied' if row['status']=='1' else 'available'
                # response["result"][pos]["status"] = 'available'
        return response
    except:
        return {"success":False}


def register_order(base_url, body):
    url = f"{base_url}/hotel/agency/api/restaurant/index.php"
    token = make_v1_token(body)
    body['token']=token
    headers = {
        'content-type': 'application/json'
    }
    response = requests.post(url, json=body, headers=headers)
    return response.json()

def register_cart(cart,restaurant,waiter,table):
    food_list={}
    for item in cart:
        food_list[item['id']]=item['quantity']

    
    bdy={
        "user": "asa", 
        "pass": "asasystem",
        "ip_id":7,
        "action":"register_order",
        "restaurant_id":restaurant,
        "food_list":food_list,
        "clerk":1,
        "send_type":0,
        "desk":table
    }
    locla_bu="http://127.0.0.1"

    return register_order(locla_bu,bdy)
    
def register_v3_cart(base_url,clerk_id,cart,restaurant,waiter,table):
    url = f"{base_url}/api/restaurant/rack/store-bonn"
    foods=[]
    for fd in cart:
        food={
            "id":fd['id'],
            "food_id":fd['id'],
            "count":fd['quantity'],
            "price_with_discount":fd['price'],
            "price":fd['price'],
            "sum_price":fd['price'],
            "service":0,
            "discount_club":0,
            "discount_manager":0,
            "tax":0,

        }
        foods.append(food)

    headers={
        'accept': 'application/json',
        'X-IP-Table-Authorization':make_token(int(clerk_id))
    }

    body={"send_type_kind":"indoor",
        "settlement_target_kind":None,
        "settlement_target_id":None,
        "foods":foods,
        "carrier_id":None,
        "desk_number":table,
        "guests_count":None,
        "description":None,
        "serve_time":None,
        "is_apply_tax":True,
        "is_apply_service":True,
        "tip_amount":None,
        "address":None,
        "phone":None,
        "applied_discount_percent":None,
        "discount_type":1,
        "discount_value":None,
        "discount_license_number":None,
        "discount_manager_id":None,
        "credit_tip":None,
        "cash_amount":None,
        "pos_amount":None,
        "pos_bank_id":None,
        "pos_card_number":None,
        "pos_reference":None,
        "is_tour_closed":0,
        "partner_tin":None,
        "is_show_final_check":None,
        "RestaurantDesk_Index":None
        }
    rsp = requests.post(url,json=body, headers=headers)
    return rsp.json()


def edit_v3_bonn(base_url,clerk_id,bonn,cart,table):
    url = f"{base_url}/api/restaurant/rack/update-bonn/{str(bonn)}"


    headers={
        'accept': 'application/json',
        'X-IP-Table-Authorization':make_token(int(clerk_id))
    }
    body={
        "send_type_kind": "indoor",
        "settlement_target_kind": "",
        "settlement_target_id": 0,
        "foods": convert_cart_bonnFoods(cart),
        "carrier_id": None,
        "desk_number": table,
        "guests_count": 0,
        "description": "",
        "serve_time": None,
        "is_apply_tax": True,
        "is_apply_service": True,
        "tip_amount": 0,
        "address": "",
        "phone": "",
        "applied_discount_percent": None,
        "discount_type": 1,
        "discount_value": "0",
        "discount_license_number": None,
        "discount_manager_id": None,
        "credit_tip": None,
        "cash_amount": None,
        "pos_amount": None,
        "pos_bank_id": None,
        "pos_card_number": None,
        "pos_reference": None,
        "is_tour_closed": 0,
        "partner_tin": None,
        "is_show_final_check": 0,
        "RestaurantDesk_Index": 0
        }
    with open('OUT','w') as file:
        file.write(str(body))
    rsp = requests.put(url,headers=headers, json=body)
    print(rsp.text)
    return rsp.json()

def view_v3_bonn(base_url,clerk_id,bonn):
    headers={
        'accept': 'application/json',
        'X-IP-Table-Authorization':make_token(int(clerk_id))
    }

    url=f"{base_url}/api/restaurant/rack/get-bonn?bonn_id={bonn}"
    rsp = requests.get(url,headers=headers)
    return rsp.json()
#____________________________________________________________specific to voice ordering
func_mapping = {
    "get_tables":{
        "V1":list_v1_restaurant_tables,
        "V3":list_restaurant_desks
    },
    "get_foods":{
        "V1":list_v1_restaurant_foods,
        "V3":list_restaurant_foods
    }
}
def api_call(version, operation, args):
    return func_mapping[operation][version](*args)




if __name__=="__main__":
    import json
    url="https://hotel.alahms.com"
    hotel_url = "http://api.asacrs.com:10020" # aban
    bu = "http://10.1.3.35:8882" #aban
    locla_bu="http://127.0.0.1"
    cb_url=  "http://10.1.3.35:8882/api/restaurant/rack/calculate-bonn"

    Bonn = '637844'

    # res = list_restaurant_foods(bu,1)
    res = edit_v3_bonn(bu,1,Bonn,None)
    # res = api_call('V3','get_tables',(bu,1))
    # res = list_v1_restaurant_foods(locla_bu,1)   
    # res = view_v3_bonn(bu,1,Bonn)
    
    with open('OUT','w',encoding='utf8')as file:
        file.write(json.dumps(res, indent=4))

