import streamlit as st
from PIL import Image
import easyocr
import requests
from transformers import pipeline
import numpy as np
from gtts import gTTS
import io

def image_to_text(image):
    reader = easyocr.Reader(['en'])
    image_array = np.array(image)  # Convert PIL Image to NumPy array
    result = reader.readtext(image_array)
    extracted_text = ' '.join([entry[1] for entry in result])
    return extracted_text

def translate_text(text, target_language):
    url = "https://api.mymemory.translated.net/get"
    params = {
        "q": text,
        "langpair": f"en|{target_language}"
    }

    # Ensure the text and target language are valid
    if not text.strip():
        return "Error: No text provided for translation."

    response = requests.get(url, params=params)
    if response.status_code == 200:
        response_data = response.json()
        return response_data.get("responseData", {}).get("translatedText", "")
    else:
        print("Translation API Error:", response.status_code, response.text)
        return "Error in translation API."

def text_to_speech(text, language_code):
    tts = gTTS(text=text, lang=language_code)
    audio_buffer = io.BytesIO()
    tts.write_to_fp(audio_buffer)
    audio_buffer.seek(0)
    return audio_buffer

def main():
    st.title("img to text to speech")
    st.write("Upload an image to extract text, translate it, and generate audio.")

    uploaded_file = st.file_uploader("Choose an image...", type=["jpg", "png", "jpeg"])

    if uploaded_file is not None:
        image = Image.open(uploaded_file)
        st.image(image, caption="Uploaded Image.", use_column_width=True)
        st.write("")

        target_language_code = {"French": "fr", "Spanish": "es", "German": "de", "Hindi": "hi", "Kannada": "kn", "Bengali": "bn"}
        target_language = st.selectbox("Select Target Language:", ["French", "Spanish", "German", "Hindi", "Kannada", "Bengali"])
        
        extracted_text = image_to_text(image)
        
        # Check if text was extracted
        if not extracted_text.strip():
            st.error("No text detected in the uploaded image. Please try another image.")
            return

        st.header("Extracted Text:")
        st.write(extracted_text)

        st.write("Translating to", target_language, "...")
        
        translated_text = translate_text(extracted_text, target_language_code[target_language])

        st.header("Translated Text:")
        st.write(translated_text)

        st.write("Generating Audio...")
        audio = text_to_speech(translated_text, target_language_code[target_language])

        st.audio(audio, format="audio/wav")

        # Generate audio in English
        st.write("Generating Audio in English...")
        english_audio = text_to_speech(extracted_text, "en")
        st.audio(english_audio, format="audio/wav", start_time=0)

if __name__ == "__main__":
    main()
