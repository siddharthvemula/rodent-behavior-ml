"""Method C trainer (Colab T4; torch and torchvision only).

ImageNet-pretrained ResNet-18, first conv summed to 1 channel, head regresses 14 numbers directly
(7 keypoints x,y in crop coordinates 0..1). L1 loss, Adam, fixed 30 epochs, the last epoch's model is kept.

    python train.py <data folder> <output folder>
"""
import math
import sys
from pathlib import Path

import numpy as np
import torch
import torchvision

SEED = 0
EPOCHS = 30
BATCH = 128
LR = 3e-4
ROTATE_DEG = 15.0
BRIGHTNESS = 0.10          # added, on the 0..1 scale
CONTRAST = 0.20            # multiplied by 1 +/- this
MEAN, STD = 0.449, 0.226   # ImageNet gray statistics
EVAL_BATCH = 512


def build_model(pretrained):
    weights = torchvision.models.ResNet18_Weights.IMAGENET1K_V1 if pretrained else None
    model = torchvision.models.resnet18(weights=weights)
    first = torch.nn.Conv2d(1, 64, 7, stride=2, padding=3, bias=False)
    with torch.no_grad():
        first.weight.copy_(model.conv1.weight.sum(1, keepdim=True))
    model.conv1 = first
    model.fc = torch.nn.Linear(model.fc.in_features, 14)
    torch.nn.init.zeros_(model.fc.weight)
    torch.nn.init.constant_(model.fc.bias, 0.5)  # start at the crop centre
    return model


def to_input(crops, device):
    return crops.to(device).float().unsqueeze(1) / 255.0


def augment(x, kp):
    """x (N,1,H,W) in 0..1, kp (N,7,2) in 0..1. No flips."""
    n, device = len(x), x.device
    angle = (torch.rand(n, device=device) * 2 - 1) * math.radians(ROTATE_DEG)
    c, s = torch.cos(angle), torch.sin(angle)
    zero = torch.zeros_like(c)
    # theta maps output positions to input positions, so points move by its transpose
    theta = torch.stack([torch.stack([c, -s, zero], 1), torch.stack([s, c, zero], 1)], 1)
    grid = torch.nn.functional.affine_grid(theta, x.shape, align_corners=False)
    x = torch.nn.functional.grid_sample(x, grid, align_corners=False)
    kp = (kp - 0.5) @ theta[:, :, :2] + 0.5
    gain = 1 + (torch.rand(n, 1, 1, 1, device=device) * 2 - 1) * CONTRAST
    shift = (torch.rand(n, 1, 1, 1, device=device) * 2 - 1) * BRIGHTNESS
    mean = x.mean((2, 3), keepdim=True)
    return ((x - mean) * gain + mean + shift).clamp(0, 1), kp


def predict(model, crops, device):
    """crops uint8 (N,128,128) numpy -> (N,7,2) numpy in crop units."""
    model.eval()
    out = []
    with torch.no_grad():
        for a in range(0, len(crops), EVAL_BATCH):
            x = to_input(torch.from_numpy(np.array(crops[a:a + EVAL_BATCH])), device)
            out.append(model((x - MEAN) / STD).reshape(-1, 7, 2).cpu().numpy())
    return np.concatenate(out)


def main():
    data, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    if (out / "preds_test.npz").exists():
        raise SystemExit("preds_test.npz already exists: the test has been run")
    torch.manual_seed(SEED)
    np.random.seed(SEED)
    device = "cuda"
    train = np.load(data / "train.npz")
    crops = torch.from_numpy(train["crops"]).to(device)
    kp = torch.from_numpy(train["kp"]).to(device)
    model = build_model(pretrained=True).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=LR)
    for epoch in range(1, EPOCHS + 1):
        model.train()
        total = 0.0
        for idx in torch.randperm(len(crops), device=device).split(BATCH):
            x, y = augment(to_input(crops[idx], device), kp[idx])
            loss = torch.nn.functional.l1_loss(model((x - MEAN) / STD).reshape(-1, 7, 2), y)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total += loss.item() * len(idx)
        print(f"epoch {epoch:2d}/{EPOCHS} train L1 {total / len(crops):.5f}", flush=True)
    torch.save(model.state_dict(), out / "model_c.pt")

    val = np.load(data / "val.npz")
    error = np.linalg.norm(predict(model, val["crops"], device) - val["kp"], axis=-1) * float(val["side"])
    print(f"VALIDATION raw px: median {np.median(error):.2f}, p90 {np.percentile(error, 90):.2f}", flush=True)

    # last step: the test crops are opened only here
    test = np.load(data / "test_crops.npz")
    np.savez_compressed(out / "preds_test.npz", pred=predict(model, test["crops"], device), frame=test["frame"],
                        mouse=test["mouse"], origin=test["origin"], present=test["present"], side=test["side"])
    print("saved", out / "preds_test.npz")


if __name__ == "__main__":
    main()
