"""Method C network and its input preprocessing. Copied unchanged from branch video-tracking-spike (tools/method_c/train.py)."""
import numpy as np
import torch
import torchvision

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


def predict(model, crops, device):
    """crops uint8 (N,128,128) numpy -> (N,7,2) numpy in crop units."""
    model.eval()
    out = []
    with torch.no_grad():
        for a in range(0, len(crops), EVAL_BATCH):
            x = to_input(torch.from_numpy(np.array(crops[a:a + EVAL_BATCH])), device)
            out.append(model((x - MEAN) / STD).reshape(-1, 7, 2).cpu().numpy())
    return np.concatenate(out)
