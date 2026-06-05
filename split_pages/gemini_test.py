# from google import genai

# # Gemini API Key
# client = genai.Client(api_key="AQ.Ab8RN6J-tAxMg8wRUGg2aF9HHXC9xNDbhKwAzpNCAK9cMqrs8w")

# # Prompt
# response = client.models.generate_content(
#     model="gemini-2.0-flash",
#     contents="Extract name, email and skills from this text: John Doe, john@gmail.com, Python, SQL"
# )

# # Output
# print(response.text)



from google import genai

# Initialize Gemini Client
client = genai.Client(
    api_key="AQ.Ab8RN6IOjcfIk5XqB8GK6u3PJwHk-Xh6Jn4tS7HK10O7z76nuQ"
)

# Sample Resume Text
resume_text = """
John Doe
Email: john@gmail.com
Skills: Python, SQL
"""

# Generate Response
response = client.models.generate_content(
    model="gemini-2.5-pro",
    contents=f"""
    Extract the following details from the resume text
    and return them in a clean structured format:

    1. Name
    2. Email
    3. Skills

    Resume Text:
    {resume_text}
    """
)

# Print Output
print("\n===== Extracted Resume Details =====\n")
print(response.text)