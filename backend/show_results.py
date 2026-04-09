import requests
from bs4 import BeautifulSoup

url = "https://www.pacswim.org/userfiles/meets/documents/2616/2025-01-25-orinda-sc-senior-open-meet---results.htm"

response = requests.get(url)
soup = BeautifulSoup(response.content, 'html.parser')

pre_tags = soup.find_all('pre')
full_text = '\n'.join([pre.text for pre in pre_tags])
lines = full_text.split('\n')

# Show first 100 lines
for i, line in enumerate(lines[:100]):
    print(f"{i}: {line}")
