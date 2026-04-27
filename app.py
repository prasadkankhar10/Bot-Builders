import streamlit as st
from PIL import Image
import easyocr
import requests
import numpy as np
import pyttsx3
import io
import base64
import re
import os
import logging
import warnings
warnings.filterwarnings("ignore", category=UserWarning)  # Suppress warnings from easyocr

# Configure logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')

# Update the image_to_text function to detect language
def image_to_text(image):
    reader = easyocr.Reader(['en', 'hi'])  # Add support for Hindi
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

def text_to_speech_pyttsx3(text, language_code):
    try:
        engine = pyttsx3.init()
        voices = engine.getProperty('voices')

        # Set voice based on language code
        if language_code == "en":
            engine.setProperty('voice', voices[0].id)  # English voice
        else:
            engine.setProperty('voice', voices[1].id)  # Alternate voice (if available)

        engine.setProperty('rate', 150)  # Set speech rate

        audio_buffer = io.BytesIO()
        engine.save_to_file(text, 'output_audio.mp3')
        engine.runAndWait()

        # Verify if the file is created
        with open('output_audio.mp3', 'rb') as f:
            audio_buffer.write(f.read())

        audio_buffer.seek(0)
        logging.info("Text-to-Speech conversion successful.")
        return audio_buffer

    except Exception as e:
        logging.error(f"Error in text_to_speech_pyttsx3: {e}")
        return None

def generate_image_caption(image):
    # Convert the image to RGB mode if it is not already compatible with JPEG
    if image.mode not in ("RGB", "L"):
        image = image.convert("RGB")

    # Convert the image to base64 for API compatibility
    buffered = io.BytesIO()
    image.save(buffered, format="JPEG")
    img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")

    # Use Hugging Face Inference API for image captioning
    api_url = "https://api-inference.huggingface.co/models/nlpconnect/vit-gpt2-image-captioning"
    hf_token = os.getenv("HF_API_TOKEN")
    headers = {"Authorization": f"Bearer {hf_token}"} if hf_token else {}
    payload = {"inputs": img_str}

    response = requests.post(api_url, headers=headers, json=payload)

    if response.status_code == 200:
        result = response.json()
        if isinstance(result, list) and len(result) > 0:
            return result[0].get("generated_text", "No caption generated.")
        else:
            return "No caption generated."
    else:
        return f"Error: {response.status_code} - {response.text}"

def simplify_text(text):
    # Basic text simplification by shortening sentences and removing complex words
    simplified_text = re.sub(r'\b(?:however|therefore|moreover|nevertheless|consequently)\b', 'so', text, flags=re.IGNORECASE)
    simplified_text = re.sub(r'\b(?:utilize|commence|terminate|endeavor)\b', 'use', simplified_text, flags=re.IGNORECASE)
    simplified_text = re.sub(r'\b(?:assistance|facilitate|accomplish)\b', 'help', simplified_text, flags=re.IGNORECASE)
    return simplified_text

def main():
    # Add a welcoming header with a friendly tone
    st.title("Welcome to Sahaj - Your AI Assistant")
    st.markdown("""    
    ### Simplify your tasks with AI-powered tools:
    - Extract text from images
    - Translate text into multiple languages
    - Convert text to speech
    - Generate captions for images

    *Let's get started!*
    """)

    # Update the sidebar for better navigation
    st.sidebar.title("Navigation")
    st.sidebar.markdown("""
    Use the options below to explore the features:
    - *Image to Text*: Extract text from images
    - *Text Translation*: Translate text into your preferred language
    - *Text-to-Speech*: Convert text into audio
    - *Image Captioning*: Generate captions for your images
    - *All-in-One*: Perform all tasks in one go
    """)

    # Tabs for organizing features
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "Image to Text", "Text Translation", "Text-to-Speech", "Image Captioning", "Language Simplification", "All-in-One"
    ])

    # Add tooltips and placeholders for better guidance
    with tab1:
        st.header("Image to Text")
        st.write("Upload an image to extract text from it.")
        uploaded_file = st.file_uploader("Upload an image (JPG, PNG, JPEG)", type=["jpg", "png", "jpeg"], key="image_to_text")
        if uploaded_file is not None:
            image = Image.open(uploaded_file)
            st.image(image, caption="Uploaded Image", use_container_width=True)
            extracted_text = image_to_text(image)
            st.subheader("Extracted Text:")
            st.write(extracted_text)

    with tab2:
        st.header("Text Translation")
        st.write("Enter text to translate it into your preferred language.")
        text_to_translate = st.text_area("Enter text here", key="text_translation", placeholder="Type or paste your text here...")
        target_language_code = {"French": "fr", "Spanish": "es", "German": "de", "Hindi": "hi", "Kannada": "kn", "Bengali": "bn"}
        target_language = st.selectbox("Select Target Language", list(target_language_code.keys()), key="translation_language")
        if st.button("Translate", key="translate_button"):
            translated_text = translate_text(text_to_translate, target_language_code[target_language])
            st.subheader("Translated Text:")
            st.write(translated_text)

    with tab3:
        st.header("Text-to-Speech")
        st.write("Convert your text into audio.")
        text_to_convert = st.text_area("Enter text here", key="text_to_speech", placeholder="Type or paste your text here...")
        language_code = st.selectbox("Select Language", ["en", "es", "fr", "de", "hi", "kn", "bn"], key="speech_language")
        if st.button("Convert to Speech", key="speech_button"):
            audio = text_to_speech_pyttsx3(text_to_convert, language_code)
            if audio:
                st.audio(audio, format="audio/wav")
            else:
                st.error("Error in text-to-speech conversion. Check logs for details.")

    with tab4:
        st.header("Image Captioning")
        st.write("Upload an image to generate a caption for it.")
        uploaded_file = st.file_uploader("Upload an image (JPG, PNG, JPEG)", type=["jpg", "png", "jpeg"], key="image_captioning")
        if uploaded_file is not None:
            image = Image.open(uploaded_file)
            st.image(image, caption="Uploaded Image", use_container_width=True)
            caption = generate_image_caption(image)
            st.subheader("Generated Caption:")
            st.write(caption)

    with tab5:
        st.header("Language Simplification")
        text_to_simplify = st.text_area("Enter text to simplify:", key="text_simplification")
        if st.button("Simplify Text", key="simplify_button"):
            simplified_text = simplify_text(text_to_simplify)
            st.subheader("Simplified Text:")
            st.write(simplified_text)

    with tab6:
        st.header("All-in-One Workflow")
        st.write("Perform all tasks in one go.")
        uploaded_file = st.file_uploader("Upload an image (JPG, PNG, JPEG)", type=["jpg", "png", "jpeg"], key="all_in_one_image")
        if uploaded_file is not None:
            image = Image.open(uploaded_file)
            st.image(image, caption="Uploaded Image", use_container_width=True)
            extracted_text = image_to_text(image)
            st.write("Extracted Text:", extracted_text)

            target_language_code = {"French": "fr", "Spanish": "es", "German": "de", "Hindi": "hi", "Kannada": "kn", "Bengali": "bn"}
            target_language = st.selectbox("Select Target Language", list(target_language_code.keys()), key="all_in_one_translation")
            translated_text = translate_text(extracted_text, target_language_code[target_language])
            st.write("Translated Text:", translated_text)

            audio = text_to_speech_pyttsx3(translated_text, target_language_code[target_language])
            if audio:
                st.audio(audio, format="audio/wav")
            else:
                st.error("Error in text-to-speech conversion. Check logs for details.")

            caption = generate_image_caption(image)
            translated_caption = translate_text(caption, target_language_code[target_language])
            st.write("Generated Caption in Selected Language:", translated_caption)

# Add custom CSS for a colorful UI
st.markdown(
    """
    <style>
    body {
        background-color: #f0f8ff;
        color: #333;
        font-family: Arial, sans-serif;
    }
    .stButton>button {
        background-color: #4CAF50;
        color: white;
        border: none;
        padding: 10px 20px;
        text-align: center;
        text-decoration: none;
        display: inline-block;
        font-size: 16px;
        margin: 4px 2px;
        cursor: pointer;
        border-radius: 8px;
    }
    .stButton>button:hover {
        background-color: #45a049;
    }
    .stFileUploader {
        background-color: #f9f9f9;
        border: 2px dashed #ccc;
        padding: 10px;
        border-radius: 8px;
    }
    .stSelectbox {
        background-color: #f9f9f9;
        border: 1px solid #ccc;
        padding: 10px;
        border-radius: 8px;
    }
    .stTextArea {
        background-color: #f9f9f9;
        border: 1px solid #ccc;
        padding: 10px;
        border-radius: 8px;
    }
    .stAudio {
        margin-top: 20px;
    }
    </style>
    """,
    unsafe_allow_html=True
)

if __name__ == "__main__":
    main()