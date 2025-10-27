# PDF Embedding Service - Test Script
# This script demonstrates how to test the service

import requests
import json
import os
from pathlib import Path

def test_health_endpoint():
    """Test the health check endpoint."""
    print("🔍 Testing health endpoint...")
    try:
        response = requests.get("http://localhost:8000/health")
        if response.status_code == 200:
            print("✅ Health check passed:", response.json())
            return True
        else:
            print("❌ Health check failed:", response.status_code)
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to service. Make sure it's running on http://localhost:8000")
        return False

def test_model_info():
    """Test the model info endpoint."""
    print("\n🔍 Testing model info endpoint...")
    try:
        response = requests.get("http://localhost:8000/api/v1/model-info")
        if response.status_code == 200:
            print("✅ Model info retrieved:", response.json())
            return True
        else:
            print("❌ Model info failed:", response.status_code)
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to service")
        return False

def create_sample_pdf():
    """Create a simple sample PDF for testing."""
    try:
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import letter
        
        filename = "sample_test.pdf"
        c = canvas.Canvas(filename, pagesize=letter)
        
        # Add some text
        c.drawString(100, 750, "Sample PDF Document")
        c.drawString(100, 700, "This is a test document for the PDF embedding service.")
        c.drawString(100, 650, "It contains multiple lines of text to test the service.")
        c.drawString(100, 600, "The service should extract this text and generate embeddings.")
        
        c.save()
        print(f"✅ Created sample PDF: {filename}")
        return filename
    except ImportError:
        print("⚠️  reportlab not installed. Creating a simple text file instead.")
        filename = "sample_test.txt"
        with open(filename, "w") as f:
            f.write("Sample text for testing the service.\nThis is a test document.")
        print(f"✅ Created sample text file: {filename}")
        return filename

def test_pdf_processing():
    """Test the PDF processing endpoint."""
    print("\n🔍 Testing PDF processing endpoint...")
    
    # Create a sample file
    sample_file = create_sample_pdf()
    
    try:
        with open(sample_file, "rb") as f:
            files = {"file": (sample_file, f, "application/pdf" if sample_file.endswith(".pdf") else "text/plain")}
            response = requests.post("http://localhost:8000/api/v1/process-pdf", files=files)
        
        if response.status_code == 200:
            result = response.json()
            print("✅ PDF processing successful!")
            print(f"   File name: {result['file_name']}")
            print(f"   Text length: {len(result['extracted_text'])} characters")
            print(f"   Token count: {result['token_count']}")
            print(f"   Embeddings count: {len(result['embeddings'])}")
            print(f"   Model used: {result['model_used']}")
            print(f"   First embedding dimension: {len(result['embeddings'][0]) if result['embeddings'] else 0}")
            return True
        else:
            print("❌ PDF processing failed:", response.status_code)
            print("   Error:", response.text)
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to service")
        return False
    except FileNotFoundError:
        print("❌ Sample file not found")
        return False
    finally:
        # Clean up sample file
        if os.path.exists(sample_file):
            os.remove(sample_file)
            print(f"🧹 Cleaned up sample file: {sample_file}")

def main():
    """Run all tests."""
    print("🧪 PDF Embedding Service - Test Suite")
    print("=====================================")
    
    tests = [
        test_health_endpoint,
        test_model_info,
        test_pdf_processing
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print(f"\n📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Service is working correctly.")
    else:
        print("⚠️  Some tests failed. Check the service logs for details.")

if __name__ == "__main__":
    main()
