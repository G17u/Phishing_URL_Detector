from OLD_src.model_loader_old import load_model

# Test PyTorch
model, mean, std = load_model("pytorch")

print("PyTorch loaded!")
print("Mean:", mean)
print("Std:", std)

# Test Random Forest
rf_model = load_model("random_forest")

print("Random Forest loaded!")
print(type(rf_model))