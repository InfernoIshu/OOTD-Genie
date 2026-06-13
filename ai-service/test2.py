import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv("c:/Users/avani/OOTD Genie/ai-service/.env")
key = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=key)

try:
    model = genai.GenerativeModel('gemini-3.5-flash')
    response = model.generate_content("What is 2+2?")
    print("Success:", response.text)
except Exception as e:
    print(f"Error: {e}")
