import os
from dotenv import load_dotenv

print(f"CWD: {os.getcwd()}")
print(f".env exists: {os.path.exists('.env')}")
if os.path.exists('.env'):
    print(f".env size: {os.path.getsize('.env')} bytes")

load_dotenv()
google_key = os.getenv("GOOGLE_API_KEY")
gemini_key = os.getenv("GEMINI_API_KEY")

print(f"GOOGLE_API_KEY found: {'Yes (Length: ' + str(len(google_key)) + ')' if google_key else 'No'}")
print(f"GEMINI_API_KEY found: {'Yes (Length: ' + str(len(gemini_key)) + ')' if gemini_key else 'No'}")
