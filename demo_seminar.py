from seminar_coach.pipeline import prepare, evaluate
st = prepare("sample/Federated_Learning_Seminar.pptx")
good = "Federated learning keeps data on the device and only sends model updates, so the server averages weights with FedAvg instead of collecting raw private data."
answers = [good if i % 2 == 0 else "I think it is good." for i in range(len(st["questions"]))]
st = evaluate(st, answers, [20, 55, 60, 90, 45, 60, 50, 80, 75, 10])
print("\n".join(st["log"])); print("FINAL SCORE", st["final_score"])
