import os
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from dotenv import load_dotenv
from google import genai
from textblob import TextBlob
from collections import Counter
import re
import textwrap
from groq import Groq

# Environment variables load
load_dotenv()

# AI Client Initialize
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# FUNCTION 1: URL se Brand Name nikalne ke liye
def get_domain_name(url_str):
    if not url_str: return ""
    try:
        if not url_str.startswith('http'): url_str = 'http://' + url_str
        domain = urlparse(url_str).netloc.replace('www.', '')
        return domain.split('.')[0].capitalize() if domain else url_str
    except:
        return url_str

# FUNCTION 2: Live website ka data padhne ke liye (Scraper)
def fetch_website_content(url):
    if not url: return ""
    try:
        if not url.startswith('http'): url = 'http://' + url
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        response = requests.get(url, headers=headers, timeout=5)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            for script in soup(["script", "style"]):
                script.extract()
            text = soup.get_text(separator=' ', strip=True)
            return text[:2000] 
        return "Website content could not be read."
    except Exception as e:
        print(f"Scraping error for {url}: {e}")
        return "Website content not accessible."
    
# CUSTOM NLP MODEL: Sentiment Analysis & Keyword Extraction
def analyze_custom_nlp(text):
    if not text or len(text) < 10:
        return "Neutral", []

    blob = TextBlob(text)
    sentiment_score = blob.sentiment.polarity
    if sentiment_score > 0.2:
        tone = "Highly Positive & Aggressive"
    elif sentiment_score < -0.1:
        tone = "Negative or Critical"
    else:
        tone = "Neutral & Informative"

    words = re.findall(r'\b[a-zA-Z]{4,}\b', text.lower())
    stopwords = {'that', 'with', 'this', 'have', 'from', 'they', 'will', 'what', 'about', 'their', 'which', 'would', 'there', 'could', 'your', 'more', 'also', 'some'}
    filtered_words = [w for w in words if w not in stopwords]
    
    most_common = Counter(filtered_words).most_common(5)
    top_keywords = [word[0] for word in most_common]

    return tone, top_keywords

# ADVANCED ALGORITHM: Keyword-Density Based Smart Chunking
def smart_chunk_text(text, keywords, chunk_size=1500):
    if len(text) <= chunk_size:
        return text

    chunks = textwrap.wrap(text, width=chunk_size, break_long_words=False)
    best_chunk = chunks[0]
    highest_score = 0

    for chunk in chunks:
        score = sum(1 for word in keywords if word in chunk.lower())
        if score > highest_score:
            highest_score = score
            best_chunk = chunk

    return best_chunk

def generate_marketing_content(product_data):
    try:
        # 1. Safe Data Extraction
        if hasattr(product_data, "model_dump"):
            data = product_data.model_dump()
        elif hasattr(product_data, "dict"):
            data = product_data.dict()
        elif isinstance(product_data, dict):
            data = product_data
        else:
            data = {"name": getattr(product_data, "name", "")}

        url = data.get("url", "").strip()
        competitor = data.get("competitor_url", "").strip()
        description = data.get("description", "").strip()
        
        # Tone aur Audience backend me extract kiya
        tone = data.get("tone", "Professional").strip()
        audience = data.get("audience", "General Audience").strip()
        
        # 2. SMART NAME ASSIGNMENT
        provided_name = data.get("name", "").strip()
        if provided_name and "campaign" not in provided_name.lower() and "product" not in provided_name.lower():
            name = provided_name
        elif url:
            name = get_domain_name(url)
        else:
            name = "Our Brand"
        
        # 3. LIVE DATA FETCHING
        raw_target_content = fetch_website_content(url)
        raw_comp_content = fetch_website_content(competitor) if competitor else ""
        
        # 4. APPLYING CUSTOM NLP MODEL
        target_tone, target_keywords = analyze_custom_nlp(raw_target_content)
        
        # 5. SMART CHUNKING
        target_site_content = smart_chunk_text(raw_target_content, target_keywords)
        
        comp_tone = ""
        comp_keywords = []
        comp_site_content = ""
        
        if competitor:
            comp_tone, comp_keywords = analyze_custom_nlp(raw_comp_content)
            comp_site_content = smart_chunk_text(raw_comp_content, comp_keywords)
        
        # 6. 🌟 SMART PROMPT ENGINEERING (Injecting Tone & Audience Data)
        prompt = f"""
        You are an expert Marketing AI.
        Target Website URL: {url}
        ACTUAL TARGET CONTENT: {target_site_content}
        
        [CUSTOM NLP ANALYSIS FOR TARGET]
        Our internal model analyzed the target website and found:
        - Current Tone: {target_tone}
        - Primary SEO Keywords: {', '.join(target_keywords) if target_keywords else 'None'}
        
        Additional User Context: {description}
        
        CRITICAL INSTRUCTIONS FOR OUTPUT GENERATION:
        1. BRAND TONE: You MUST write the entire marketing copy strictly in a '{tone}' tone. 
        2. TARGET AUDIENCE: The content MUST be tailored explicitly for '{audience}'. Speak directly to them and address their specific needs.
        3. Base your marketing strictly on the actual content provided. Use the Primary SEO Keywords in your posts. NO introductory or concluding sentences outside the requested format.
        """
        
        if competitor:
            comp_name = get_domain_name(competitor)
            prompt += f"""
            Competitor Website URL: {competitor}
            ACTUAL COMPETITOR CONTENT: {comp_site_content}
            
            [CUSTOM NLP ANALYSIS FOR COMPETITOR]
            Our internal model analyzed the competitor website and found:
            - Current Tone: {comp_tone}
            - Primary SEO Keywords: {', '.join(comp_keywords) if comp_keywords else 'None'}
            
            CRITICAL FORMATTING RULE: You MUST divide your response into exactly TWO parts, separated by the exact string: ===SPLIT===
            
            Part 1 (Above the delimiter - Marketing Strategy for {name}): Output ONLY the following 5 sections using '### ' for headings:
            ### 🚀 Product Positioning & Difference
            [Write a strong paragraph on how {name} positions itself differently and why it is the better choice compared to {comp_name}. Highlight our keywords.]
            
            ### 📱 Instagram Post
            [Write an engaging Instagram caption for {name} with emojis and hashtags.]
            
            ### 🐦 X (Twitter) Post
            [Write a viral-style tweet promoting {name}.]
            
            ### ✉️ Cold Email Draft
            **Subject:** [Write a highly clickable subject line]
            
            [Write a 2-paragraph cold email pitching {name}'s value over {comp_name}.]
            
            ### 💡 Strategic Conclusion
            [Write a concise, powerful concluding thought summarizing why {name} is the ultimate choice and the immediate next step to take.]
            
            ===SPLIT===
            
            Part 2 (Below the delimiter - Marketing Strategy for {comp_name}): Output ONLY the following 5 sections using '### ' for headings:
            ### 🚀 Product Positioning & Difference
            [Write a strong paragraph on how {comp_name} positions itself differently and why it is the better choice compared to {name}. Highlight their keywords.]
            
            ### 📱 Instagram Post
            [Write an engaging Instagram caption for {comp_name} with emojis and hashtags.]
            
            ### 🐦 X (Twitter) Post
            [Write a viral-style tweet promoting {comp_name}.]
            
            ### ✉️ Cold Email Draft
            **Subject:** [Write a highly clickable subject line]
            
            [Write a 2-paragraph cold email pitching {comp_name}'s value over {name}.]
            
            ### 💡 Strategic Conclusion
            [Write a concise, powerful concluding thought summarizing why {comp_name} is the ultimate choice and the immediate next step to take.]
            """
        else:
            prompt += f"""
            Output ONLY the following 5 sections exactly as formatted below, using '### ' for headings:
            ### Product Positioning
            [Write a strong paragraph on {name}'s unique positioning in the market.]
            
            ### Instagram Post
            [Write an engaging Instagram caption for {name} with emojis and hashtags.]
            
            ### X (Twitter) Post
            [Write a viral-style tweet promoting {name}.]
            
            ### Cold Email Draft
            **Subject:** [Write a highly clickable subject line]
            
            [Write a 2-paragraph cold email pitching {name}'s core value.]
            
            ### Strategic Conclusion
            [Write a concise, powerful concluding thought summarizing the overall campaign strategy and the immediate next step.]
            """
            
        # 🔥 FIX: Duplicate hata diya, ab sirf ek hi clean prompt bacha hai
        prompt += f"""
        
        CRITICAL INSTRUCTION:
        This is a fresh request (Timestamp: {time.time()}).
        You MUST provide a completely UNIQUE variation. Do not repeat previous outputs.
        
        🔥 VISUAL PROMPT ENGINE INSTRUCTION (CRITICAL FOR ACCURACY):
        At the very end of your entire response, you MUST generate a highly detailed prompt for an AI Image Generator. 
        
        CRITICAL RULE: DO NOT just use the brand name or abstract concepts. You MUST describe the ACTUAL PHYSICAL PRODUCT.
        - BAD PROMPT: "A marketing image of pTron TWS"
        - GOOD PROMPT: "A close-up of sleek, modern wireless earbuds resting in an open matte-black charging case, placed on a wooden desk with neon blue studio lighting."
        - BAD PROMPT: "Image for Infosys consulting"
        - GOOD PROMPT: "A modern futuristic server room with glowing blue lights and a professional tech workspace."
        
        Analyze the category ({data.get('category', '')}) and product ({name}), figure out what the physical object is, and describe it visually.
        Do not ask for text or logos in the image (AI is bad at spelling). 
        Format it exactly like this:
        [IMAGE_PROMPT]
        A hyper-realistic, 4k cinematic marketing photography of [Detailed Physical Description of the product and environment].
        [/IMAGE_PROMPT]
        """

        # MULTI-MODEL FALLBACK ROUTER LOGIC
        try:
            print("⏳ Attempting to generate with Primary Model (Gemini)...")
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt
            )
            
            if response.text:
                print("✅ Success: Generated via Gemini!")
                return response.text
            else:
                raise Exception("Empty response from Gemini")
                
        except Exception as primary_error:
            print(f"⚠️ Gemini Failed (Error: {primary_error}). Switching to Fallback Model...")
            
            try:
                print("⏳ Attempting to generate with Fallback Model (Llama 3 via Groq)...")
                groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))                
                chat_completion = groq_client.chat.completions.create(
                    messages=[
                        {
                            "role": "user",
                            "content": prompt,
                        }
                    ],
                    model="llama-3.1-8b-instant", 
                )
                
                print("✅ Success: Generated via Groq (Llama 3)!")
                return chat_completion.choices[0].message.content
                
            except Exception as fallback_error:
                print(f"❌ Fallback also failed: {fallback_error}")
                return "❌ All AI Models are currently facing high traffic. Please try again in a few minutes."
        
    except Exception as e:
        print(f"AI Generation Error: {e}")
        return f"❌ AI Server Error: {str(e)}"                                                                      