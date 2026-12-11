from sql_agent import query_database


question = (
    "How many records are in the "
    "heart disease dataset?"
)

answer = query_database(
    "heart_disease.db",
    question
)

print("\nFinal Answer:")
print(answer)