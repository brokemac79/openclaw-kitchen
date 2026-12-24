"""Read-only Grocy compatibility check. No local data sent."""
import json
from urllib.request import urlopen

for path, keys in {"stock":{"product_id","amount","amount_opened","best_before_date"},
                   "objects/meal_plan":{"day","type","done"},
                   "objects/shopping_list":{"product_id","amount","done"}}.items():
    with urlopen("https://demo.grocy.info/api/"+path,timeout=10) as response:
        rows=json.load(response)
    if not rows or not all(keys.issubset(row) for row in rows):
        raise ValueError("Check schema or empty demo: "+path)
    print(path,"OK")
