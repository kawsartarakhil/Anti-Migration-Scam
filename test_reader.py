from services.file_reader import extract_content

print("\n--- TEXT TEST ---")
print(extract_content("Looking for workers. No experience required.", "text"))

print("\n--- IMAGE TEST ---")
print(extract_content("sample.png", "image"))

print("\n--- PDF TEST ---")
print(extract_content("sample.pdf", "pdf"))

print("\n--- WEBSITE TEST ---")
print(extract_content("https://example.com", "link"))