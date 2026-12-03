"""E2E 학생 모델: 작은 CNN + 속도 + 안내 신호별 출력 갈래(조건부 모방학습) → 웨이포인트 6개."""
from __future__ import annotations

import torch
from torch import nn

N_CMD = 4
N_WP = 6
SPEED_SCALE = 15.0  # m/s → 대략 0~1


def _conv(cin: int, cout: int, k: int) -> nn.Sequential:
    return nn.Sequential(nn.Conv2d(cin, cout, k, stride=2, padding=k // 2, bias=False), nn.BatchNorm2d(cout),
                         nn.ReLU(inplace=True))


class E2ENet(nn.Module):
    """입력: img (B,3,64,160) 0~1, speed (B,1) m/s, cmd (B,) 정수. 출력: (B,6,2) 내 차 좌표계 m."""

    def __init__(self):
        super().__init__()
        self.stem = nn.Sequential(_conv(3, 32, 5), _conv(32, 64, 3), _conv(64, 96, 3), _conv(96, 128, 3),
                                  _conv(128, 192, 3), nn.AdaptiveAvgPool2d((2, 5)), nn.Flatten())
        self.fuse = nn.Sequential(nn.Linear(192 * 10 + 1, 256), nn.ReLU(inplace=True))
        self.heads = nn.ModuleList(
            nn.Sequential(nn.Linear(256, 128), nn.ReLU(inplace=True), nn.Linear(128, N_WP * 2)) for _ in range(N_CMD))

    def forward(self, img: torch.Tensor, speed: torch.Tensor, cmd: torch.Tensor) -> torch.Tensor:
        h = self.fuse(torch.cat([self.stem(img), speed / SPEED_SCALE], dim=1))
        allh = torch.stack([head(h) for head in self.heads], dim=1)  # (B, 4, 12)
        idx = cmd.long().view(-1, 1, 1).expand(-1, 1, N_WP * 2)
        return torch.gather(allh, 1, idx).view(-1, N_WP, 2)


def param_count(net: nn.Module) -> int:
    return sum(p.numel() for p in net.parameters())
