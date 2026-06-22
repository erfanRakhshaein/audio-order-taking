LANGUAGE = "FA"
digits = {
    'one':'1',
    'two':'2',
    'three':'3',
    'four':'4',
    'five':'5',
    'six':'6',
    'seven':'7',
    'eight':'8',
    'nine':'9',
    'zero':'0',
    'to':'2',
    'too':'2',
    'for':'4',
    'ten':'10',
    'ten': '10',
    'eleven': '11',
    'twelve': '12',
    'thirteen': '13',
    'fourteen': '14',
    'fifteen': '15',
    'sixteen': '16',
    'seventeen': '17',
    'eighteen': '18',
    'nineteen': '19',
    'twenty': '20',
    'thirty': '30',
    'forty': '40',
    'fifty': '50',
    'sixty': '60',
    'seventy': '70',
    'eighty': '80',
    'ninety': '90',
    "first": "01",
    "second": "02",
    "third": "03",
    "fourth": "04",
    "fifth": "05",
    "sixth": "06",
    "seventh": "07",
    "eighth": "08",
    "ninth": "09",
    "tenth": "10",
    "eleventh": "11",
    "twelfth": "12",
    "thirteenth": "13",
    "fourteenth": "14",
    "fifteenth": "15",
    "sixteenth": "16",
    "seventeenth": "17",
    "eighteenth": "18",
    "nineteenth": "19",
    "twentieth": "20",
    "twenty-first": "21",
    "twenty-second": "22",
    "twenty-third": "23",
    "twenty-fourth": "24",
    "twenty-fifth": "25",
    "twenty-sixth": "26",
    "twenty-seventh": "27",
    "twenty-eighth": "28",
    "twenty-ninth": "29",
    "thirtieth": "30",
    "thirty-first": "31",


    
    'یک': '1',
    'یکم':'1',
    'دو': '2',
    'دوتا':'2',
    'سه': '3',
    'س':'3',
    'چهار': '4',
    'پنج': '5',
    'شش': '6',
    'شیشه':'6',
    'هفت': '7',
    'هشت': '8',
    'نه': '9',
    'نوع':'9',
    'صفر': '0',
    'سفت':'0',
    'صفت':'0',
    'سفید':'0',
    "اول": "1",
    "دوم": "2",
    "سوم": "3",
    "چهارم": "4",
    "پنجم": "5",
    "ششم": "6",
    "هفتم": "7",
    "هشتم": "8",
    "نهم": "9",
    "دهم": "10",
    "یازدهم": "11",
    "دوازدهم": "12",
    "سیزدهم": "13",
    "چهاردهم": "14",
    "پانزدهم": "15",
    "شانزدهم": "16",
    "هفدهم": "17",
    "هجدهم": "18",
    "نوزدهم": "19",
    "بیستم": "20",
    'ده':'10',
    'یازده':'11',
    'دوازده':'12',
    'سیزده':'13',
    'چهارده':'14',
    'پانزده':'15',
    'شانزده':'16',
    'هفده':'17',
    'هجده':'18',
    'نوزده':'19',
    'سی':'30',
    'چهل':'40',
    'پنجاه':'50',
    'شصت':'60',
    'هفتاد':'70',
    'هشتاد':'80',
    'نود':'90',
    'صد':'100',
    'دویست':'200',
    'سیصد':'300',
    'چهارصد':'400',
    'پانصد':'500',
    'ششصد':'600',
    'هفتصد':'700',
    'هشتصد':'800',
    'نهصد':'900',

}
double_digits={
    'بیست':'2',
    'سی':'3',
    'چهل':'4',
    'پنجاه':'5',
    'شصت':'6',
    'هفتاد':'7',
    'هشتاد':'8',
    'نود':'9',
    "دهم": "10",
    "یازدهم": "11",
    "دوازدهم": "12",
    "سیزدهم": "13",
    "چهاردهم": "14",
    "پانزدهم": "15",
    "شانزدهم": "16",
    "هفدهم": "17",
    "هجدهم": "18",
    "نوزدهم": "19",
    "بیستم": "20",
    'ده':'10',
    'یازده':'11',
    'دوازده':'12',
    'سیزده':'13',
    'چهارده':'14',
    'پانزده':'15',
    'شانزده':'16',
    'هفده':'17',
    'هجده':'18',
    'نوزده':'19',
    'twenty': '2',
    'thirty': '3',
    'forty': '4' ,
    'fifty': '5',
    'sixty': '6',
    'seventy': '7',
    'eighty': '8',
    'ninety': '9' 
}
triple_digits={
    'صد':'1',
    'دویست':'2',
    'سیصد':'3',
    'چهارصد':'4',
    'پانصد':'5',
    'ششصد':'6',
    'هفتصد':'7',
    'هشتصد':'8',
    'نهصد':'9'

}

fa_en_numbers = {
    '0':'۰',
    '1':'۱',
    '2':'۲',
    '3':'۳',
    '4':'۴',
    '5':'۵',
    '6':'۶',
    '7':'۷',
    '8':'۸',
    '9':'۹',
}

def is_int(var):
    try:
        int_variable = int(var)
        return(True)
    except ValueError:
        return(False)


def get_numbers(inp):
    if is_int(inp):
        return(inp)
    else:
        inp += " safety "
        buf = ''
        splt = inp.split()
        for i in range(len(splt)):
            if (splt[i] in triple_digits and splt[i+1]=='و') or (splt[i] in triple_digits and splt[i+1]!='safety'):
                buf += triple_digits[splt[i]]
                if splt[i+2] not in double_digits:
                    buf += '0'
            elif (splt[i] in double_digits and splt[i+1]=='و')or(splt[i] in  double_digits and splt[i+1]!= "safety"):
                buf += double_digits[splt[i]]
            elif splt[i] in digits:
                buf += digits[splt[i]]
        return(buf)
    return False
    
def convert_numbers_farsi(number):
    output = ''
    number = str(number)
    for i in range(len(number)):
        if number[i] in fa_en_numbers:
            output += fa_en_numbers[number[i]]
        else:
            output += number[i]
    return(output)