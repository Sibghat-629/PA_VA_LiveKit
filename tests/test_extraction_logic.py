import re

def test_extraction(text):
    name_patterns = [
        r"(?:i am|i'm|im|mera naam|my name is|call me|this is)\s+([a-zA-Z]+(?:\s+[a-zA-Z]+)*)",
        r"name\s+is\s+([a-zA-Z]+(?:\s+[a-zA-Z]+)*)",
        r"([a-zA-Z]+(?:\s+[a-zA-Z]+)*)\s+(?:hoon|hai|bol raha hoon)"
    ]
    name_match = None
    for pattern in name_patterns:
        match = re.search(pattern, text.lower())
        if match:
            name_match = match.group(1).strip().title()
            break
            
    city_match = re.search(r"(?:from|in|looking in|at|for)\s+([a-zA-Z]+(?:\s+[a-zA-Z]+)?)", text.lower())
    budget_match = re.search(r"(?:budget(?:\s+is)?|up to|around|spending)\s+([0-9]+(?:\s*(?:crore|lakh|m|k))?)", text.lower())
    
    city = city_match.group(1).title() if city_match else None
    budget = budget_match.group(1).upper() if budget_match else None
    
    return {"name": name_match, "city": city, "budget": budget}

test_cases = [
    ("Hi, I am Ahmed from Lahore. My budget is 50 Lakh.", {"name": "Ahmed", "city": "Lahore", "budget": "50 LAKH"}),
    ("Call me Ali, I'm looking in Karachi. Budget is 2 Crore.", {"name": "Ali", "city": "Karachi", "budget": "2 CRORE"}),
    ("Ji mera naam Faraz hai, Faisalabad mein plot chahiye. Budget around 80 lakh.", {"name": "Faraz", "city": "Faisalabad", "budget": "80 LAKH"}),
    ("Ahmed bol raha hoon Karachi se.", {"name": "Ahmed", "city": "Karachi", "budget": None}),
]

print("🧪 Testing Updated Extraction Logic:")
for text, expected in test_cases:
    result = test_extraction(text)
    status = "✅" if result == expected else "❌"
    print(f"Text: '{text}'")
    print(f"  Result:   {result}")
    print(f"  Expected: {expected} {status}")
