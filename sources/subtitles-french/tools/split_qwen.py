"""split_qwen.py <qwen.json> <boxes reference.json> <movies out.json> <boxes out.json>: the results
for the movies and for Enriquez's scenes apart, as movie_cues.py takes them."""
import json, sys
q = json.load(open(sys.argv[1], encoding='utf-8'))
boxes = set(json.load(open(sys.argv[2], encoding='utf-8')))
json.dump({k: v for k, v in q.items() if k not in boxes}, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({k: v for k, v in q.items() if k in boxes}, open(sys.argv[4], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
