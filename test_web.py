# test_web.py
import requests

BASE_URL = "http://localhost:8001"

def test_register():
    """Test user registration"""
    print("=== Testing Registration ===")
    url = f"{BASE_URL}/register"
    data = {
        "username": "johndoe",
        "password": "mysecurepass123"
    }
    
    try:
        response = requests.post(url, json=data)
        print(f"Status: {response.status_code}")
        if response.ok:
            print(f"✅ User created: {response.json()}")
        else:
            print(f"❌ Failed: {response.text}")
        return response
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def test_login():
    """Test user login"""
    print("\n=== Testing Login ===")
    url = f"{BASE_URL}/token"
    data = {
        "username": "johndoe",
        "password": "mysecurepass123"
    }
    
    try:
        response = requests.post(url, data=data)  # form data
        print(f"Status: {response.status_code}")
        if response.ok:
            token_data = response.json()
            print(f"✅ Login successful: {token_data}")
            return token_data.get("access_token")
        else:
            print(f"❌ Failed: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def test_profile(token):
    """Test getting user profile"""
    print("\n=== Testing Profile ===")
    url = f"{BASE_URL}/users/me"
    headers = {"Authorization": f"Bearer {token}"}
    
    try:
        response = requests.get(url, headers=headers)
        print(f"Status: {response.status_code}")
        if response.ok:
            print(f"✅ Profile: {response.json()}")
        else:
            print(f"❌ Failed: {response.text}")
        return response
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def test_web_pages():
    """Test HTML pages are accessible"""
    print("\n=== Testing Web Pages ===")
    pages = ["/", "/login", "/register"]
    
    for page in pages:
        url = f"{BASE_URL}{page}"
        try:
            response = requests.get(url)
            print(f"✅ {page}: Status {response.status_code}")
        except Exception as e:
            print(f"❌ {page}: Error {e}")

if __name__ == "__main__":
    # Test web pages first
    test_web_pages()
    
    # Test full flow
    test_register()
    token = test_login()
    if token:
        test_profile(token)