from sklearn.metrics import cohen_kappa_score

# Example: replace these with real scores (0-5) from human graders vs your /grade-answer API
human_scores = [4, 5, 2, 3, 4, 1, 5, 3, 2, 4]
model_scores = [4, 5, 2, 4, 4, 1, 4, 3, 2, 4]

kappa = cohen_kappa_score(human_scores, model_scores)
weighted_kappa = cohen_kappa_score(human_scores, model_scores, weights="quadratic")

print(f"Cohen's Kappa (Exact):     {kappa:.4f}")
print(f"Quadratic Weighted Kappa:  {weighted_kappa:.4f}")