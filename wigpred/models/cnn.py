import torch
from torch import nn


class CNNNet(nn.Module):
    # Convolutii in timp (TCN). Dilatarile 1, 2, 4, 8 inseamna ca reteaua vede
    # ultimele 31 de sesiuni din fereastra
    def __init__(self, n_inputs, hidden, dropout, layers=4):
        super().__init__()
        self.convs = nn.ModuleList([
            nn.Conv1d(n_inputs if i == 0 else hidden, hidden, kernel_size=3, dilation=2 ** i)
            for i in range(layers)
        ])
        self.head = nn.Sequential(nn.Dropout(dropout), nn.Linear(hidden, 1))

    def forward(self, x):
        x = x.transpose(1, 2)
        for i, conv in enumerate(self.convs):
            # Completam doar la stanga, ca sa nu vedem zile viitoare
            out = torch.relu(conv(nn.functional.pad(x, (2 * 2 ** i, 0))))
            x = out if i == 0 else x + out
        return self.head(x[:, :, -1]).squeeze(-1)
