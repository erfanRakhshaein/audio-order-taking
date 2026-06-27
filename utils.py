import os
import json
import urllib.request
import subprocess

def download_file(fromPath, toPath, savingName):
    # Ensure the target directory exists
    if not os.path.exists(toPath):
        os.makedirs(toPath)

    # Construct the full path where the file will be saved
    destination = os.path.join(toPath, savingName)

    try:
        # Using wget or curl for downloading the file
        # Check if wget is available
        if subprocess.run(['which', 'wget'], capture_output=True).returncode == 0:
            subprocess.run(['wget', '-O', destination, fromPath], check=True)
        # If wget is not available, try using curl
        elif subprocess.run(['which', 'curl'], capture_output=True).returncode == 0:
            subprocess.run(['curl', '-o', destination, fromPath], check=True)
        else:
            print("Neither 'wget' nor 'curl' is installed. Install one to proceed.")
    except subprocess.CalledProcessError as e:
        print(f"An error occurred while downloading the file: {e}")
    else:
        print(f"File downloaded successfully to {destination}")



def list_files_in_directory(directory_path):
    file_names = []
    for root, dirs, files in os.walk(directory_path):
        for file in files:
            file_names.append(file)
    return file_names

def update_config(key, newValue):
    cnf = open("config.json","r")
    cnfdic = json.load(cnf)
    cnfdic[key]= newValue
    cnf = open("config.json","w")
    cnf.write(json.dumps(cnfdic,indent=2))

def alter_front(val):
    with open("frontendPipe", "w") as fifo:
        fifo.write(str(val))

def send_on_pipe(val,pipe_path):
    with open(pipe_path, "w") as fifo:
        fifo.write(str(val))

def receive_on_pipe(fifo_path):
    while True:
        with open(fifo_path, "r") as fifo:
            data_received = fifo.read()
            return(data_received)
        
def get_from_config(key):
    cnf = open("config.json","r")
    conf = cnf.read()
    config = json.loads(conf)
    return(config[key])

def read_file(fileName):
    f = open(fileName,"r")
    content = f.read()
    return(content)

def readStoryLine(operation,step):
    cnf = open("storyLine.json","r")
    conf = cnf.read()
    config = json.loads(conf)
    return(config[operation][step])

# def download_file(fromPath,toPath, savingName):
#     # try:
#     urllib.request.urlretrieve(fromPath, filename=f"{toPath}/{savingName}")
#     return(True)
#     # except Exception as e:
#     #     return(e)
    
def load_env_file(filepath='.env'):
    with open(filepath, 'r') as file:
        for line in file:
            # Remove comments and strip whitespace
            line = line.strip()
            if line and not line.startswith('#'):
                key, value = line.split('=', 1)  # Split on the first '=' only
                os.environ[key.strip()] = value.strip()

def read_json(jsonName):
    f = open(jsonName,"r")
    jval = f.read()
    dic = json.loads(jval)
    return(dic)

def read_file(fileName):
    h = open(fileName,"r")
    history = h.read()
    return(history)

def write_file(val, fileName):
    h = open(fileName,'w')
    h.write(val)

def update_json(jsonName,key, newValue):
    cnf = open(jsonName,"r")
    cnfdic = json.load(cnf)
    cnfdic[key]= newValue
    cnf = open(jsonName,"w")
    cnf.write(json.dumps(cnfdic,indent=2))

def read_env_file(filepath=".env"):
    """
    Reads a .env file and returns a dictionary of key-value pairs.

    :param filepath: Path to the .env file (default: ".env")
    :return: dict containing environment variables
    """
    env_vars = {}
    try:
        with open(filepath, "r") as file:
            for line in file:
                line = line.strip()
                # Skip comments and empty lines
                if not line or line.startswith("#"):
                    continue
                # Split only on the first '='
                if "=" in line:
                    key, value = line.split("=", 1)
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")  # remove quotes
                    env_vars[key] = value
    except FileNotFoundError:
        print(f"⚠️ File '{filepath}' not found.")
    return env_vars