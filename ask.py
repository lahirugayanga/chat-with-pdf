import core

user_query = input("What do you want to know about growing vegetables?\n\n")
result = core.answer(user_query)

print("\n\n---------------------\n\n")
print(result["answer"])
print("\n--- sources ---")
for c in result["citations"]:
    print(f"[{c['score']}] {c['source']} p.{c['page']}")