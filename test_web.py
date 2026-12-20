from services.web_reader import extract_website_text

url = input("Enter a website URL: ")

text = extract_website_text(url)

print("\nExtracted website text:")
print(text)