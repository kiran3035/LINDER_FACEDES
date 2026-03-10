import os
from google import genai

def test_gemini():
    print(f"Connecting to GCP Project: {os.environ.get('GCP_PROJECT_ID', 'sooners-webapp')}")
    # Initialize client (will automatically use Vertex AI if application-default credentials are set)
    # The client will try to infer the project from the environment if Vertex AI is active
    
    # We explicitly configure for Vertex AI to ensure it uses the GCP project
    client = genai.Client(
        vertexai=True,
        project="sooners-webapp",
        location="us-central1"
    )
    
    print("Sending prompt to Gemini via google-genai SDK...")
    response = client.models.generate_content(
        model='gemini-2.0-flash-001',
        contents='Initiate setup test. Say "GCP connection successful!"'
    )
    
    print("\n--- Response ---\n")
    print(response.text)
    print("\n----------------\n")
    print("Gemini API access via auto-discovered credentials successful!")

if __name__ == "__main__":
    test_gemini()
