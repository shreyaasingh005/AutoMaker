import os
import json
import time
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

# Initialize Gemini API
api_key = os.getenv("GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)
    # Use gemini-2.5-flash as default fast model
    model = genai.GenerativeModel("gemini-2.5-flash")
else:
    model = None
    print("[Warning] GEMINI_API_KEY not found in environment. Using rule-based fallback.")

def generate_fallback_campaign(title, domain, content, platform="Instagram", preferred_tone="Auto-Detect"):
    """
    Rule-based campaign generator when Gemini API is unavailable,
    customized by target platform and campaign tone.
    """
    clean_title = title.replace(" - Fallback", "").strip()
    words = clean_title.split()
    subject = words[0] if words else "Product"
    
    # Establish tone style prefix/adjectives
    tone_desc = preferred_tone
    if preferred_tone == "Auto-Detect":
        tone_desc = "Professional & Engaging"
        
    tone_lower = tone_desc.lower()
    
    # Select lead text based on tone
    if "quirky" in tone_lower or "fun" in tone_lower:
        lead = f"✨ Ready to shake things up? Say hello to {subject}! Emojis loaded, boredom defeated."
        cta = f"👉 Discover the magic at {domain} right now! 🎉"
    elif "minimalist" in tone_lower or "luxur" in tone_lower:
        lead = f"Refined. Elegant. {subject} redefines modern standards with understated luxury."
        cta = f"Explore at {domain}."
    elif "bold" in tone_lower or "energetic" in tone_lower:
        lead = f"🔥 STOP SCROLLING! {subject} is here to level up your game. High performance, zero excuses."
        cta = f"⚡ GRAB YOURS TODAY at {domain}! ⚡"
    else: # Professional / Corporate / Default
        lead = f"Experience the future of {subject}. Combining premium quality, advanced features, and tailored solutions for your workflows."
        cta = f"Visit {domain} to learn more and request a demo."

    # Format output based on platform constraints
    if platform == "Instagram":
        caption = f"{lead} The upgrade you've been waiting for. {cta} #Innovation #{subject} #Marketing"
    elif platform == "LinkedIn":
        caption = (
            f"🚀 Transforming how we approach our daily business routines with {subject}.\n\n"
            f"Key benefits:\n"
            f"• Tailored efficiency\n"
            f"• Advanced engineering\n"
            f"• Seamless scalability\n\n"
            f"{cta} #Business #Leadership #Tech #{subject}"
        )
    elif platform == "X (Twitter)":
        # Keep it short (under 280 chars)
        short_lead = lead[:180]
        caption = f"{short_lead} {cta} #{subject}"
    elif platform == "Facebook":
        caption = f"{lead} Join thousands of satisfied customers who have made the switch. We'd love to hear your thoughts! {cta}"
    else: # Default platform
        caption = f"{lead} {cta}"
        
    # Tone-based fallback image prompts (highly descriptive, text/logo-free)
    if "quirky" in tone_lower or "fun" in tone_lower:
        image_prompt = (
            f"A vibrant, playful commercial backdrop for {clean_title}. "
            f"Featuring bright pastel colors, whimsical geometric shapes, "
            f"soft studio lighting, 3d product styling, energetic composition, photorealistic, 8k."
        )
    elif "minimalist" in tone_lower or "luxur" in tone_lower:
        image_prompt = (
            f"An elegant, minimalist display for {clean_title}. "
            f"Featuring a dark slate background, warm metallic accents, "
            f"sleek studio lighting, high-end luxurious texture, "
            f"cinematic composition, shot on 85mm lens, photorealistic, 8k."
        )
    elif "bold" in tone_lower or "energetic" in tone_lower:
        image_prompt = (
            f"A high-contrast, dynamic action poster style for {clean_title}. "
            f"Featuring vivid neon colors, motion blur trails, "
            f"intense spotlighting, energetic composition, modern commercial look, photorealistic, 8k."
        )
    else: # Professional / Corporate / Default
        image_prompt = (
            f"A sleek, professional corporate display for {clean_title}. "
            f"Featuring clean white and deep navy tones, glass reflections, "
            f"balanced architectural studio lighting, smooth gradient backdrops, depth of field, photorealistic, 8k."
        )

    return {
        "tone": f"{tone_desc} (Fallback)",
        "caption": caption,
        "image_prompt": image_prompt
    }

def generate_campaign_data(scraped_data, platform="Instagram", preferred_tone="Auto-Detect"):
    """
    Analyze brand tone, synthesize a social media post caption + CTA based on platform preference, 
    and translate it into a structured image generation prompt.
    """
    title = scraped_data.get("title", "Modern Brand")
    content = scraped_data.get("content", "")
    domain = scraped_data.get("domain", "website")
    
    # Check if Gemini model is available
    if not model or not api_key:
        print(f"[Info] Gemini API not configured. Triggering rule-based fallback campaign for {platform} / {preferred_tone}.")
        return generate_fallback_campaign(title, domain, content, platform, preferred_tone)
        
    prompt = f"""
You are an elite digital marketing specialist, copywriter, and creative art director.
Analyze the following scraped website data:

Title: {title}
Domain: {domain}
Content: {content[:3000]}

Your objective is to generate campaign copy and an image asset prompt customized for:
- Target Platform: {platform}
- Preferred Tone: {preferred_tone} (If "Auto-Detect", analyze the brand's natural tone from the content and determine the best fit).

Requirements for the output:
1. "tone": Describe the brand's tone in a few words (e.g. "Sleek, minimalist, luxurious" or "Vibrant, friendly, energetic").
2. "caption": Create an engaging marketing caption tailored specifically for {platform}.
   - For Instagram: Include appropriate emojis, a hook, a description, and 3-4 relevant hashtags.
   - For LinkedIn: Keep it professional and structured. Use bullet points if helpful, write in an insightful industry tone, and add business hashtags.
   - For X (Twitter): Keep the entire caption (including CTA and hashtags) strictly under 280 characters. Make it punchy and engaging.
   - For Facebook: Write a friendly, conversational post designed to build community engagement, including a clear CTA.
3. "cta": A strong call-to-action tailored to the platform.
4. "image_prompt": A highly detailed prompt for an Image Generation AI (like Stable Diffusion) to create a matching marketing graphic. Avoid text/logos in the image prompt, and focus on physical objects, composition, colors, mood, lighting, and textures that match the tone.

Return raw JSON only, fitting this schema:
{{
  "tone": "string",
  "caption": "string",
  "cta": "string",
  "image_prompt": "string"
}}
"""

    # Retry logic for API calls
    for attempt in range(3):
        try:
            response = model.generate_content(
                prompt,
                generation_config={
                    "response_mime_type": "application/json",
                    "temperature": 0.7
                }
            )
            
            # Parse response text
            data = json.loads(response.text)
            
            # Combine caption and CTA if separated
            caption_text = data.get("caption", "").strip()
            cta_text = data.get("cta", "").strip()
            if cta_text and cta_text not in caption_text:
                full_caption = f"{caption_text} {cta_text}"
            else:
                full_caption = caption_text
                
            return {
                "tone": data.get("tone", "Professional & Clean"),
                "caption": full_caption,
                "image_prompt": data.get("image_prompt", "")
            }
            
        except Exception as e:
            print(f"[Warning] Gemini API attempt {attempt + 1} failed: {e}")
            time.sleep(2 ** attempt)  # Exponential backoff
            
    print("[Error] All Gemini API attempts failed. Falling back to rule-based generation.")
    return generate_fallback_campaign(title, domain, content, platform, preferred_tone)