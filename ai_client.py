# pyrefly: ignore [missing-import]
from google import genai
# pyrefly: ignore [missing-import]
from google.genai import types
import os

def ask_gemini_research(prompt, api_key, timeout=20):
    """
    Performs online AI research using Google Search grounding.
    """
    if not api_key:
        return "Error: No API key provided.", []
    
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model='gemini-3.6-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[{"google_search": {}}],
                temperature=0.7,
            )
        )
        
        answer = response.text
        sources = []
        
        try:
            if response.candidates and response.candidates[0].grounding_metadata:
                metadata = response.candidates[0].grounding_metadata
                if hasattr(metadata, 'grounding_chunks') and metadata.grounding_chunks:
                    for chunk in metadata.grounding_chunks:
                        if chunk.web and chunk.web.uri:
                            sources.append({
                                "title": chunk.web.title or chunk.web.uri,
                                "url": chunk.web.uri
                            })
        except Exception:
            pass
            
        return answer, sources
    except Exception as e:
        err_msg = str(e)
        if "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg:
            return (
                "⚠️ Rate Limit Reached (429 Resource Exhausted):\n"
                "You have sent too many requests in a short time or exceeded your free tier limit.\n"
                "Please wait 30–60 seconds before trying your query again.", 
                []
            )
        return f"AI Service Error: {err_msg}", []


def analyze_image(image_path, prompt, api_key, timeout=20):
    """
    Analyzes an uploaded farm image using Gemini Vision.
    """
    if not api_key:
        return "Error: No API key provided."
        
    try:
        client = genai.Client(api_key=api_key)
        
        with open(image_path, "rb") as f:
            image_bytes = f.read()
            
        ext = image_path.lower().split('.')[-1]
        mime_map = {
            'jpg': 'image/jpeg',
            'jpeg': 'image/jpeg',
            'png': 'image/png',
            'bmp': 'image/bmp'
        }
        mime_type = mime_map.get(ext, 'image/jpeg')

        response = client.models.generate_content(
            model='gemini-3.6-flash',
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                prompt
            ]
        )
        return response.text
    except Exception as e:
        err_msg = str(e)
        if "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg:
            return (
                "⚠️ Rate Limit Reached (429 Resource Exhausted):\n"
                "You have hit the request rate limit for image scanning. "
                "Please wait a moment before trying another photo diagnosis."
            )
        return f"Vision Analysis Error: {err_msg}"